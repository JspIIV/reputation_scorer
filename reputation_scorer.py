# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

from genlayer import *
import json


class ReputationScorer(gl.Contract):
    scores: TreeMap[str, str]
    score_count: bigint

    def __init__(self) -> None:
        self.score_count = bigint(0)

    @gl.public.write
    def score_address(self, wallet_address: str, activity_description: str) -> None:
        def analyze() -> str:
            task = (
                "You are a blockchain reputation analyst.\n"
                "Evaluate the following wallet address and its described on-chain activity.\n\n"
                "WALLET: " + wallet_address + "\n"
                "ACTIVITY: " + activity_description + "\n\n"
                "Return ONLY a JSON object:\n"
                "{\"score\": \"TRUSTED\", \"confidence\": \"HIGH\", \"reasoning\": \"one sentence\"}\n\n"
                "Rules:\n"
                "- score must be exactly TRUSTED, NEUTRAL, or SUSPICIOUS\n"
                "- confidence must be HIGH, MEDIUM, or LOW\n"
                "- reasoning must be one sentence\n"
                "Return ONLY the JSON."
            )
            raw = gl.nondet.exec_prompt(task)
            raw = raw.strip()
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            raw = raw.strip()
            start = raw.find("{")
            end = raw.rfind("}") + 1
            if start >= 0 and end > start:
                raw = raw[start:end]
            parsed = json.loads(raw)
            score = parsed.get("score", "NEUTRAL")
            if score not in ("TRUSTED", "NEUTRAL", "SUSPICIOUS"):
                score = "NEUTRAL"
            confidence = parsed.get("confidence", "MEDIUM")
            if confidence not in ("HIGH", "MEDIUM", "LOW"):
                confidence = "MEDIUM"
            reasoning = str(parsed.get("reasoning", ""))
            return json.dumps({"score": score, "confidence": confidence, "reasoning": reasoning})

        result_str = gl.eq_principle.prompt_comparative(
            analyze,
            principle="The score field must match: both must agree on TRUSTED, NEUTRAL, or SUSPICIOUS."
        )

        score_id = str(int(self.score_count))
        self.scores[score_id] = json.dumps({
            "id": score_id,
            "wallet": wallet_address,
            "activity": activity_description,
            "result": json.loads(result_str),
        })
        self.score_count = bigint(int(self.score_count) + 1)

    @gl.public.view
    def get_score(self, score_id: str) -> str:
        data = self.scores.get(score_id, None)
        if data is None:
            return json.dumps({"error": "Score not found"})
        return data

    @gl.public.view
    def get_all_scores(self) -> str:
        all_scores = {}
        for i in range(int(self.score_count)):
            sid = str(i)
            all_scores[sid] = json.loads(self.scores.get(sid, "{}"))
        return json.dumps(all_scores)

    @gl.public.view
    def get_total_count(self) -> bigint:
        return self.score_count
