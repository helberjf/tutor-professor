"""Source-grounded exam generation, without paid provider requests."""
from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("APP_ENV", "test")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps" / "api"))

from services import exam_question_generation_service as generation


def question(domain="Redes", text="Como proteger os dados transmitidos?"):
    return dict(domain=domain, question=text,
                options=["Utilizar TLS", "Desativar TLS", "Enviar texto puro", "Compartilhar a chave", "Remover a autenticação"],
                correct_options=["Utilizar TLS"], response_type="single", difficulty="hard",
                explanation="TLS protege dados em trânsito.",
                option_explanations={"Utilizar TLS": "Protege o tráfego.", "Desativar TLS": "Remove a proteção.",
                                     "Enviar texto puro": "Expõe os dados.", "Compartilhar a chave": "Expõe o segredo.",
                                     "Remover a autenticação": "Elimina a verificação da identidade."},
                source_excerpt="TLS protege dados em trânsito.")


class GenerationTests(unittest.TestCase):
    def sources(self):
        return [dict(domain=name, source_label=f"Material {name}", content=f"{name}: TLS protege dados em trânsito.")
                for name in ("Redes", "Segurança", "Banco de dados")]

    def test_plan_covers_all_topics_and_preserves_exact_total(self):
        plan = generation.build_coverage_plan(self.sources(), 11)
        self.assertEqual(sum(p["count"] for p in plan), 11)
        self.assertTrue(all(p["count"] >= 1 for p in plan))
        self.assertEqual([p["domain"] for p in plan], [s["domain"] for s in self.sources()])

    def test_insufficient_count_and_missing_source_fail_before_paid_generation(self):
        with self.assertRaisesRegex(ValueError, "3"):
            generation.build_coverage_plan(self.sources(), 2)
        with self.assertRaisesRegex(ValueError, "material"):
            generation.build_coverage_plan([dict(domain="Redes", source_label="Aula", content="")], 5)

    def test_weighted_plan_does_not_drop_a_small_domain(self):
        sources = self.sources()
        plan = generation.build_coverage_plan(sources, 20, [dict(name=s["domain"], weight=w)
                                               for s, w in zip(sources, (0.8, 0.1, 0.1))])
        self.assertEqual(sum(p["count"] for p in plan), 20)
        self.assertGreater(plan[0]["count"], plan[1]["count"])
        self.assertTrue(all(p["count"] for p in plan))

    def test_recurring_mistakes_rank_before_errors_corrected_later(self):
        records = [dict(question_id=1, correct=False, order=1, question="Primeira", selected_options=[]),
                   dict(question_id=1, correct=True, order=3, question="Primeira", selected_options=["Correta"]),
                   dict(question_id=2, correct=False, order=2, question="Segunda", selected_options=["Errada"])]
        selected = generation.select_mistakes(records)
        self.assertEqual([q["question_id"] for q in selected], [2, 1])
        self.assertEqual(selected[1]["selected_options"], [])

    def test_reviewer_does_not_receive_the_proposed_key_or_explanation(self):
        q = question()
        prompt = generation.build_review_prompt([q], self.sources()[0])
        data = json.loads(prompt.split("ITEMS_JSON:\n", 1)[1])
        self.assertNotIn("correct_options", data[0])
        self.assertNotIn("explanation", data[0])
        self.assertNotIn("option_explanations", data[0])

    def test_rejected_blind_review_never_returns_a_publishable_batch(self):
        calls = []
        def provider(**kwargs):
            calls.append(kwargs)
            if "ITEMS_JSON:" in kwargs["prompt"]:
                return json.dumps({"reviews": [{"index": 0, "approved": True, "correct_options": ["Desativar TLS"]}]})
            return json.dumps({"questions": [question()]})
        with self.assertRaisesRegex(ValueError, "revis"):
            generation.generate_competition_batch(subject_name="Informática", source=self.sources()[0],
                count=1, existing_questions=[], context="", ai_config=None, generate=provider)
        self.assertLessEqual(len(calls), 6)

    def test_unverifiable_source_excerpt_is_rejected(self):
        q = question()
        q["source_excerpt"] = "Uma afirmação ausente do material fornecido."
        with self.assertRaisesRegex(ValueError, "fonte"):
            generation.validate_supported_batch([q], source=self.sources()[0], count=1, existing_questions=[])

    def test_reviewed_batch_keeps_per_option_feedback(self):
        def provider(**kwargs):
            if "ITEMS_JSON:" in kwargs["prompt"]:
                return json.dumps({"reviews": [{"index": 0, "approved": True, "correct_options": ["Utilizar TLS"]}]})
            return json.dumps({"questions": [question()]})
        items = generation.generate_competition_batch(subject_name="Informática", source=self.sources()[0],
            count=1, existing_questions=[], context="", ai_config=None, generate=provider)
        self.assertEqual(items[0]["option_explanations"]["Desativar TLS"], "Remove a proteção.")

    def test_history_uses_actual_counts_and_separates_modes(self):
        rows = [dict(id=1, mode="standard", question_count=3, correct_count=2, finished_at="2026-12-10"),
                dict(id=2, mode="competition", question_count=4, correct_count=1, finished_at="2026-12-10")]
        history = generation.error_history(rows)
        self.assertEqual(history[0]["error_percent"], 33.33)
        self.assertEqual(history[1]["mode"], "competition")

    def test_domain_case_cannot_break_coverage_accounting(self):
        q = question(domain="redes")
        items = generation.validate_supported_batch([q], source=self.sources()[0], count=1, existing_questions=[])
        self.assertEqual(items[0]["domain"], "Redes")

    def test_plan_normalizes_whitespace_and_preflights_long_names(self):
        sources = [dict(domain="  Banco  de dados ", source_label="Aula", content="TLS protege dados em trânsito.")]
        self.assertEqual(generation.build_coverage_plan(sources, 1)[0]["domain"], "Banco de dados")
        sources[0]["domain"] = "x" * 121
        with self.assertRaisesRegex(ValueError, "120"):
            generation.build_coverage_plan(sources, 1)


if __name__ == "__main__":
    unittest.main()
