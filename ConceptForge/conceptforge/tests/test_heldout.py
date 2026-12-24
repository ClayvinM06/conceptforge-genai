import io
import json
import tempfile
import unittest
from contextlib import contextmanager, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from evaluation import assessment_dataset as ds
from evaluation import assessment_metrics as stats
from evaluation import heldout as study
from evaluation.assessment_prompts import ARMS, build_prompt


def make_label(verdict, tag):
    return dict(correctness=verdict, misconception_id=tag)


class TestHeldout(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        loc = patch.object(ds, "directory", return_value=Path(tmp.name)/"Week 6.1"/"Assessment")
        self.addCleanup(loc.stop)
        self.folder = loc.start().return_value
        self.out = study.directory()
        self.rows, self.key, self.digest = ds.load()
        self.items = [r for r in self.rows if r["split"] == "test"]
        self.sent = []
        self.failure = None
        self.bad = None

    def freeze(self):
        first = {r["id"]: ds.decision(r, "uncertain", "NONE", "SIMULATED PRIVATE NOTE") for r in self.items}
        state = dict(dataset=self.digest, split="test", first=first, resolved={})
        for row in ds.conflicts(self.items, state, self.key):
            state["resolved"][row["id"]] = ds.decision(row, "incorrect", "NONE", "SIMULATED PRIVATE NOTE")
        ds.write_json(self.folder/"test_review.json", state)
        ds.finalise(self.folder,self.items,self.key,state)
        jobs,count,manifest = study.prepare()
        self.assertEqual(count,40)
        return jobs, manifest

    @contextmanager
    def client(self, model):
        def send(prompt):
            self.sent.append(prompt)
            if self.failure == len(self.sent):
                err = RuntimeError("PRIVATE ERROR")
                err.code = 503
                raise err
            answer = dict(correctness="uncertain", misconception_id="NONE", evidence="",
                          final_value="", confidence="low", feedback="Explain your choice.")
            return dict(text="{" if self.bad == len(self.sent) else json.dumps(answer),
                        model_version="fake", total_tokens=88)
        yield send

    def execute(self, jobs, manifest, limit=120, sdk="offline"):
        with redirect_stdout(io.StringIO()):
            return study.run(self.out,jobs,manifest,limit,sdk,self.client,0)

    def test_exact_paired_design(self):
        jobs,_,_ = study.prepare()
        self.assertEqual(len(jobs),120)
        self.assertEqual({(j["case"], j["arm"]) for j in jobs},
                         {(r["id"], a) for r in self.items for a in ARMS})
        for row in self.items:
            for job in (j for j in jobs if j["case"] == row["id"]):
                self.assertEqual(job["prompt"], build_prompt(job["arm"],row["question_id"],row["answer"]))
                self.assertNotIn(row["id"], job["prompt"])
                self.assertNotIn(self.key[row["id"]]["rationale"],job["prompt"])

    def test_preview_before_review(self):
        with patch("sys.argv",["heldout"]), redirect_stdout(io.StringIO()) as output:
            study.main()
        self.assertIn("0/40",output.getvalue())
        self.assertFalse(self.out.exists())

    def test_draft_blocks_live(self):
        with patch("sys.argv",["heldout","--run"]), self.assertRaises(ValueError):
            study.main()
        self.assertFalse(self.out.exists())

    def test_changed_prompt_blocks_run(self):
        with patch.object(study, "build_prompt", return_value="changed"), self.assertRaises(ValueError):
            study.prepare()

    def test_extract_decisions_without_notes(self):
        jobs,manifest = self.freeze()
        self.assertNotEqual(manifest["labels"],manifest["first"])
        self.assertNotIn("PRIVATE NOTE",json.dumps([manifest,jobs]))

    def test_changed_review_blocks_resume(self):
        self.freeze()
        path=self.folder/"test_final.json"
        data=ds.read_json(path)
        data["labels"].clear()
        ds.write_json(path,data)
        with self.assertRaises(ValueError):
            study.prepare()

    def test_limit_resume_error_and_completion(self):
        jobs,m = self.freeze()
        self.failure = 2
        self.assertEqual(self.execute(jobs,m,3),1)
        self.assertEqual(len(self.sent),2)
        self.execute(jobs,m,3)
        self.assertEqual(len(self.sent),5)
        self.assertEqual(self.sent[1], self.sent[2])
        self.execute(jobs,m)
        self.execute(jobs,m)
        self.assertEqual(len(self.sent),121)
        data,results,step = study.load_progress(self.out,jobs,m)
        self.assertEqual(step,120)
        self.assertEqual(len(results),121)
        self.assertNotIn("PRIVATE ERROR",json.dumps(data))
        self.assertEqual(results[1]["issue"], "CF-503")
        self.assertEqual([self.sent[0]]+self.sent[2:],[j["prompt"] for j in jobs])

    def test_no_retry_of_invalid_reply(self):
        jobs,m = self.freeze()
        self.bad = 1
        self.execute(jobs,m,1)
        self.execute(jobs,m,1)
        _,events,step = study.load_progress(self.out,jobs,m)
        self.assertEqual((step,events[0]["status"], events[1]["status"]),(2,"invalid","ok"))

    def test_incomplete_report_blocked(self):
        jobs,m = self.freeze()
        self.execute(jobs,m,3)
        with self.assertRaises(ValueError):
            study.report(False)
        self.assertFalse((self.out/"test_report").exists())

    def test_sdk_change_and_corrupt_log(self):
        jobs,m = self.freeze()
        self.execute(jobs,m,1)
        with self.assertRaises(ValueError):
            self.execute(jobs,m,1,"different")
        file=self.out/"heldout.json"
        altered=ds.read_json(file)
        altered["attempts"][0]["text"]="changed"
        ds.write_json(file,altered)
        with self.assertRaises(ValueError):
            self.execute(jobs,m,1)
        self.assertEqual(len(self.sent),1)

    def test_export_two_label_sets(self):
        jobs,m=self.freeze()
        self.execute(jobs,m)
        with patch("evaluation.assessment_figures.draw"),redirect_stdout(io.StringIO()):
            study.report(False)
        data=ds.read_json(self.out/"test_report"/"analysis.json")
        self.assertEqual(len(data["tables"]["decisions"]),120)
        self.assertEqual(data["tables"]["first_pass_scores"][0]["joint_matches"],40)
        self.assertLess(data["tables"]["scores"][0]["joint_matches"],40)


class TestExperimentMetrics(unittest.TestCase):
    def test_binary_detection_and_misses(self):
        pos=make_label("incorrect","M01")
        neg=make_label("correct","NONE")
        rows=[dict(expected=y,raw=p) for y,p in [(pos,pos),(neg,neg),(neg,pos),(pos,neg),(pos,None)]]
        m=stats.metrics(rows,"raw")
        for key in ("precision","recall","false_positive_rate","false_negative_rate","f1"):
            self.assertEqual(m[key],.5)
        self.assertEqual(m["joint_accuracy"],.4)
        self.assertEqual(m["missing_positive"],1)

    def test_undefined_rates(self):
        p=make_label("correct","NONE")
        m=stats.metrics([dict(expected=p,raw=p)],"raw")
        for key in ("precision","recall","f1","false_negative_rate"):
            self.assertIsNone(m[key])
        self.assertEqual(m["false_positive_rate"],0)

    def test_wrong_code_is_not_exact_match(self):
        m=stats.metrics([dict(expected=make_label("incorrect","M02"),raw=make_label("incorrect","M03"))],"raw")
        self.assertEqual(m["tp"],1)
        self.assertEqual(m["joint_matches"],0)

    def test_unavailable_column_and_real_uncertainty(self):
        p=make_label("uncertain","NONE")
        rows=[dict(expected=p,validated=None),dict(expected=p,validated=p)]
        grid=stats.matrix(rows,"validated",0,ds.VERDICTS)
        self.assertEqual(grid[-1], [0,0,0,1,1])
        self.assertEqual(stats.metrics(rows,"validated")["uncertain"],1)

    def test_pairwise_comparison(self):
        p=make_label("correct","NONE")
        rows=[dict(case="example",arm=a,expected=p,raw=p if a=="C" else None) for a in ARMS]
        results=list(stats.paired(rows,"raw"))
        self.assertEqual(results[0]["neither"],1)
        self.assertEqual(results[1]["right_only"],1)
        self.assertEqual(results[2]["right_minus_left"],1)

    def test_missing_and_duplicate_cases(self):
        row=dict(status="ok",arm="A",case="x")
        with self.assertRaises(ValueError):
            stats.tables([row]*3,{"x":make_label("incorrect","M01")})
