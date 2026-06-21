from __future__ import annotations

from ragas.metrics._faithfulness import Faithfulness


class FaithfulnessScorer:
    def __init__(self) -> None:
        self._scorer = Faithfulness()

    async def ascore(self, user_input: str, response: str, retrieved_contexts: list[str]) -> float:
        from ragas.llms import llm_factory  # noqa: F401

        result = await self._scorer.ascore(
            user_input=user_input,
            response=response,
            retrieved_contexts=retrieved_contexts,
        )
        return float(result)
