from enum import Enum


class ConversationState(str, Enum):
    START = "start"

    IDENTIFYING_CUSTOMER = "identifying_customer"

    DISCUSSING_PAYMENT = "discussing_payment"

    PAYMENT_LINK_REQUESTED = "payment_link_requested"

    PAYMENT_COMMITMENT = "payment_commitment"

    WAITING_FOR_PAYMENT = "waiting_for_payment"

    PAYMENT_CONFIRMED = "payment_confirmed"

    NEEDS_MORE_TIME = "needs_more_time"

    PAYMENT_DIFFICULTY = "payment_difficulty"

    DISPUTED = "disputed"

    DECLINED = "declined"

    ESCALATED = "escalated"

    COMPLETED = "completed"