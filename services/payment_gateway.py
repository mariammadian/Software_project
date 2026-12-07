"""
Payment gateway (FR10, FR11). New in the refined design (fix 8).

Banking is handled by an external, PCI DSS compliant gateway, which is
out of scope. The controllers only know the PaymentGateway interface,
so the simulated one here can be replaced by a real one later.
"""
import uuid
from abc import ABC, abstractmethod


class GatewayResult:
    def __init__(self, success: bool, reference: str = "", message: str = ""):
        self.success = success
        self.reference = reference
        self.message = message


class PaymentGateway(ABC):
    @abstractmethod
    def charge(self, amount_egp: float, description: str) -> GatewayResult:
        """Ask the gateway to take the money and report back."""


class SimulatedGateway(PaymentGateway):
    """Always succeeds unless told to fail, so the tests can try both paths."""

    def __init__(self, should_succeed: bool = True):
        self.should_succeed = should_succeed

    def charge(self, amount_egp: float, description: str) -> GatewayResult:
        if not self.should_succeed:
            return GatewayResult(False, message="Payment declined by the gateway.")
        return GatewayResult(True, reference="GW-" + uuid.uuid4().hex[:8].upper(),
                             message="Payment approved.")
