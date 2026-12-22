"""Read-only source connectors: one contract (`check`, `list`, `fetch`), one client factory."""

from __future__ import annotations

from theauditflow.config import SourceSettings
from theauditflow.connectors.base import Connector


def build_connectors(settings: SourceSettings) -> list[Connector]:
    """The configured sources, from operator configuration only. Unconfigured sources are absent."""
    from theauditflow.connectors.drive import DriveConnector
    from theauditflow.connectors.folder import FolderConnector
    from theauditflow.connectors.nextcloud import NextcloudConnector

    out: list[Connector] = []
    if (nc := settings.nextcloud_source()) is not None:
        out.append(NextcloudConnector(nc))
    if (drive := settings.drive_source()) is not None:
        out.append(DriveConnector(drive))
    if (folder := settings.folder_source()) is not None:
        out.append(FolderConnector(folder))
    return out
