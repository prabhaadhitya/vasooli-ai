from abc import ABC, abstractmethod

from app.models.voice_intent import IntentResult


class IntentClassifier(ABC):

    @abstractmethod
    def classify(
        self,
        customer_message: str,
    ) -> IntentResult:
        pass