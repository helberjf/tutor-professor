"""Save the reviewed ChatGPT-authored Sol 6.1 paper, without any AI API calls.

Dry-run by default. Existing exams, answers and course progress are never edited.
The database must already have migration 0047. The --backup snapshot precedes
the insertion transaction; repeated execution with the same bank is idempotent.
"""
from __future__ import annotations

import os
import argparse
import hashlib
import json
import random
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'apps' / 'api'), str(ROOT / 'scripts')]

from dotenv import dotenv_values
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool
from sqlmodel import Session, select
from models.database import ChildProfile, User, ProgrammingSubject, ProgrammingTopic, ProgrammingQuestion, Exam, ExamPaper, ExamQuestion
from services.exam_service import validate_exam_question_batch, import_exam_questions, study_question_to_exam_record
from dva_c02_v3_catalog import load_catalog, catalog_hash

# The account that receives the seeded content. Set SEED_OWNER_EMAIL or pass --email.
TARGET_EMAIL = os.environ.get("SEED_OWNER_EMAIL", "learner@example.test")
TARGET_CHILD = 'Henrique'
SUBJECT_ID = 30
SUBJECT_NAME = 'DVA-C02 — Revisão Sol 6.1'
EXAM_NAME = SUBJECT_NAME
QUOTAS = {'Development with AWS Services': 21, 'Security': 17, 'Deployment': 15, 'Troubleshooting and Optimization': 12}
WEIGHTS = dict(zip(QUOTAS, (0.32, 0.26, 0.24, 0.18)))


def load_bank() -> tuple[list[dict], list[dict], str]:
    lessons = load_catalog()
    by_order = {lesson.order: lesson for lesson in lessons}
    rows = []
    for suffix in ('development', 'security', 'deployment', 'operations'):
        rows.extend(json.loads((ROOT/'scripts'/'content'/f'dva_c02_sol61_competition_{suffix}.json').read_text(encoding='utf-8')))
    if len(rows) != 65 or Counter(q['domain'] for q in rows) != Counter(QUOTAS):
        raise ValueError('The bank must contain exactly 65 questions at the declared domain quotas.')
    if {q['topic_order'] for q in rows} != set(range(1,35)):
        raise ValueError('Every one of the 34 course topics must be represented.')
    sources = []
    for order, lesson in by_order.items():
        content = lesson.path.read_text(encoding='utf-8').split('## Questões',1)[0].rstrip()
        domain = next(q['domain'] for q in rows if q['topic_order']==order)
        sources.append(dict(topic_order=order, domain=domain, source_label=lesson.title,
                            content=content, sha256=hashlib.sha256(content.encode()).hexdigest()))
    source_by_order = {s['topic_order']:s for s in sources}
    validated = validate_exam_question_batch(rows, domains=[dict(name=d,weight=w) for d,w in WEIGHTS.items()], existing_questions=[])
    for raw, clean in zip(rows, validated):
        source = source_by_order[raw['topic_order']]['content']
        if len(raw['question'])>1000 or len(raw['explanation'])>2000 or clean.question!=raw['question'].strip():
            raise ValueError('Question/explanation cannot be silently truncated or reformatted.')
        reasons = raw.get('option_explanations')
        if not isinstance(reasons,dict) or set(reasons)!=set(raw['options']) or any(not reason.strip() for reason in reasons.values()):
            raise ValueError('Every option needs its own explanation.')
        excerpt = raw.get('source_excerpt','')
        if len(excerpt)<20 or excerpt not in source:
            raise ValueError(f"Missing literal lesson evidence for topic {raw['topic_order']}: {raw['question'][:60]}")
        if raw['response_type']=='multiple' and (len(raw['correct_options'])!=2 or 'Selecione DUAS respostas.' not in raw['question']):
            raise ValueError('Multiple-response items must explicitly ask for exactly two responses.')
    digest = hashlib.sha256(json.dumps(rows,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    return rows, sources, digest


def _subject(session: Session) -> ProgrammingSubject:
    user = session.exec(select(User).where(User.email==TARGET_EMAIL)).one()
    child = session.exec(select(ChildProfile).where(ChildProfile.user_id==user.id,ChildProfile.name==TARGET_CHILD)).one()
    subject = session.get(ProgrammingSubject,SUBJECT_ID)
    if subject is None or subject.child_id!=child.id or subject.name!=SUBJECT_NAME:
        raise ValueError('Subject does not match the requested account/profile/name.')
    context = json.loads(subject.context or '{}')
    if context.get('catalog_sha256') and context['catalog_sha256']!=catalog_hash(load_catalog()):
        raise ValueError('The saved course differs from the reviewed local catalog; refusing to claim fidelity.')
    return subject


def seed_paper(session: Session) -> dict:
    raw, sources, digest = load_bank()
    subject = _subject(session)
    exam = session.exec(select(Exam).where(Exam.child_id==subject.child_id,Exam.name==EXAM_NAME).with_for_update()).one_or_none()
    if exam is not None and (exam.subject_id!=SUBJECT_ID or exam.code!='DVA-C02'):
        raise ValueError('Exam name is already in use by another preparation.')
    if exam:
        for paper in session.exec(select(ExamPaper).where(ExamPaper.exam_id==exam.id)).all():
            try:
                metadata = json.loads(paper.context)
            except (ValueError,TypeError):
                continue
            if metadata.get('bank_sha256')==digest:
                saved = session.exec(select(ExamQuestion).where(ExamQuestion.paper_id==paper.id)).all()
                if paper.status!='ready' or len(saved)!=65 or {q.id for q in saved}!=set(paper.question_ids):
                    raise ValueError('An earlier import of this bank is incomplete; refusing to duplicate it.')
                return dict(status='already_ready',exam_id=exam.id,paper_id=paper.id,questions=65,minutes=130,bank_sha256=digest,paid_ai_calls=0)
    if exam is None:
        exam = Exam(child_id=subject.child_id,subject_id=subject.id,code='DVA-C02',name=EXAM_NAME,
                    question_count=65,duration_minutes=130,passing_percent=72,
                    domains=[dict(name=d,weight=w) for d,w in WEIGHTS.items()])
        session.add(exam); session.flush()
        # The economical mode uses ONLY the already presented course questions.
        # Copy into this NEW preparation; never modify the original exercises.
        topics=session.exec(select(ProgrammingTopic).where(ProgrammingTopic.subject_id==subject.id)
                            .order_by(ProgrammingTopic.order_index,ProgrammingTopic.id)).all()
        domain_by_order={s['topic_order']:s['domain'] for s in sources}
        topic_domains={t.id:domain_by_order.get(i,'Development with AWS Services') for i,t in enumerate(topics,1)}
        records=[study_question_to_exam_record(domain=topic_domains.get(q.topic_id,'Development with AWS Services'),question=q.question,
                    options=q.options,correct_option=q.correct_option,explanation=q.explanation)
                 for q in session.exec(select(ProgrammingQuestion).where(ProgrammingQuestion.subject_id==subject.id,
                                                                        ProgrammingQuestion.child_id==subject.child_id)).all()]
        existing_normal,_=import_exam_questions(records,existing_questions=[])
        for q in existing_normal:
            # Domain follows the reviewed 34-lesson syllabus, not a guessed label.
            session.add(ExamQuestion(exam_id=exam.id,**q.__dict__))
        session.flush()
    existing=[q.question for q in session.exec(select(ExamQuestion).where(ExamQuestion.exam_id==exam.id)).all()]
    clean=validate_exam_question_batch(raw,domains=exam.domains,existing_questions=existing)
    plan=[dict(domain=d,count=count,source_label=f"Curso Sol 6.1: {sum(s['domain']==d for s in sources)} aulas; revisão no ChatGPT") for d,count in QUOTAS.items()]
    paper=ExamPaper(exam_id=exam.id,child_id=subject.child_id,status='planned',question_count=65,duration_minutes=130,
        plan=plan,sources=sources,context=json.dumps(dict(method='chatgpt-in-chat-no-provider',bank_sha256=digest,
        catalog_sha256=catalog_hash(load_catalog()),scoring='Treino percentual; não reproduz a nota escalonada oficial AWS.')))
    session.add(paper);session.flush()
    ids=[]
    for q,metadata in zip(clean,raw):
        row=ExamQuestion(exam_id=exam.id,paper_id=paper.id,**q.__dict__,
            option_explanations=metadata['option_explanations'],source_excerpt=metadata['source_excerpt'])
        row.options=random.Random(q.question_key).sample(row.options,len(row.options))
        session.add(row);session.flush();ids.append(row.id)
    paper.question_ids=ids
    paper.status='ready'
    session.add(paper);session.flush()
    return dict(status='created_ready',exam_id=exam.id,paper_id=paper.id,questions=65,minutes=130,
                bank_sha256=digest,paid_ai_calls=0,domain_counts=QUOTAS)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--env-file',type=Path,required=True)
    parser.add_argument('--url-key',default='SUPABASE_DIRECT_URL')
    parser.add_argument('--backup',type=Path,required=True)
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    load_bank()  # All content checks happen before contacting the database.
    values=dotenv_values(args.env_file,interpolate=False)
    url=make_url(values[args.url_key])
    if url.get_backend_name()!='postgresql':
        parser.error('Expected PostgreSQL configured in the requested env file.')
    if (url.host or '').endswith('.pooler.supabase.com'):
        url=url.set(port=5432)
    engine=create_engine(url,poolclass=NullPool,connect_args={'connect_timeout':10,'options':'-c statement_timeout=120000 -c lock_timeout=15000'})
    with Session(engine) as session:
        subject=_subject(session)
        before=[e.model_dump(mode='json') for e in session.exec(select(Exam).where(Exam.subject_id==subject.id)).all()]
        args.backup.parent.mkdir(parents=True,exist_ok=True)
        with args.backup.open('x',encoding='utf-8') as out:
            json.dump(dict(timestamp_utc=datetime.utcnow().isoformat(),subject_id=subject.id,exams_before=before),out,ensure_ascii=False,indent=2)
        result=seed_paper(session)
        if args.apply:
            session.commit()
        else:
            session.rollback()
        print(json.dumps(dict(result,mode='committed' if args.apply else 'dry_run_rolled_back'),ensure_ascii=False,indent=2))
    engine.dispose()


if __name__=='__main__':
    main()
