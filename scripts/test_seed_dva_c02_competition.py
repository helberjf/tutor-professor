"""The ChatGPT-authored paper must be complete and incur no provider usage."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'apps' / 'api')]
from sqlmodel import SQLModel, Session, create_engine, select
from models.database import ChildProfile, User, ProgrammingSubject, ProgrammingTopic, Exam, ExamPaper, ExamQuestion, UsageRecord
import seed_dva_c02_competition as seed


class SeedTests(unittest.TestCase):
    def test_bank_is_complete_and_source_grounded(self):
        rows, sources, digest = seed.load_bank()
        self.assertEqual(len(rows), 65)
        self.assertEqual({q['topic_order'] for q in rows}, set(range(1,35)))
        self.assertEqual({d:sum(q['domain']==d for q in rows) for d in seed.QUOTAS}, seed.QUOTAS)
        self.assertGreaterEqual(sum(q['response_type']=='multiple' for q in rows), 12)
        self.assertEqual(len(digest),64)

    def test_seed_is_idempotent_preserves_previous_exams_and_never_calls_ai(self):
        engine=create_engine('sqlite://')
        SQLModel.metadata.create_all(engine)
        with Session(engine) as session:
            user=User(email=seed.TARGET_EMAIL, first_name='Teste',last_name='Conta', password_hash='not-real',cpf_hash='synthetic-test-cpf')
            session.add(user);session.flush()
            child=ChildProfile(user_id=user.id,name=seed.TARGET_CHILD,age_group='9-12')
            session.add(child);session.flush()
            subject=ProgrammingSubject(id=seed.SUBJECT_ID,child_id=child.id,name=seed.SUBJECT_NAME)
            session.add(subject);session.flush()
            for i in range(34):
                session.add(ProgrammingTopic(subject_id=subject.id,title=f'Tópico {i+1}',order_index=i))
            previous=Exam(child_id=child.id,subject_id=subject.id,name='Simulado anterior',code='DVA-C02')
            session.add(previous);session.commit()
            with patch('services.phrase_generator_service.PhraseGenerationService.generate_json_text',side_effect=AssertionError('paid AI is forbidden')):
                first=seed.seed_paper(session)
                session.commit()
                second=seed.seed_paper(session)
                session.commit()
            self.assertEqual(first['paper_id'],second['paper_id'])
            self.assertEqual(len(session.exec(select(ExamPaper)).all()),1)
            self.assertEqual(len(session.exec(select(ExamQuestion).where(ExamQuestion.paper_id==first['paper_id'])).all()),65)
            self.assertEqual(session.get(Exam,previous.id).name,'Simulado anterior')
            self.assertEqual(session.exec(select(UsageRecord)).all(),[])
            paper=session.get(ExamPaper,first['paper_id'])
            self.assertEqual((paper.status,paper.duration_minutes),('ready',130))


if __name__=='__main__':
    unittest.main()
