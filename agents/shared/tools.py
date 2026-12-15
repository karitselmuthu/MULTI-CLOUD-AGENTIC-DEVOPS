"""Planning tool contract and module catalog."""

from typing import Protocol

from apps.api.contracts import Cloud


class ModuleCatalog(Protocol):
    def supports(self, cloud: Cloud, module: str) -> bool: ...


class MockModuleCatalog:
    SUPPORTED_MODULES = ("sandbox-api", "managed-app", "ephemeral-app")
    SUPPORTED_CLOUDS = (Cloud.AWS, Cloud.GCP, Cloud.BOTH)

    def supports(self, cloud: Cloud, module: str) -> bool:
        # Cloud.AZURE commented out for future Azure support
        return module in self.SUPPORTED_MODULES and cloud in self.SUPPORTED_CLOUDS
