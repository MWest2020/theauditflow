"""Read-only source connectors: one contract (`check`, `list`, `fetch`), one client factory."""

from __future__ import annotations

from dataclasses import dataclass

from theauditflow.config import SourceSettings
from theauditflow.connectors.base import Connector


@dataclass(frozen=True)
class ConfiguredSource:
    """A connector with the id and label the scan records it under. Order is configuration order."""

    id: str
    kind: str
    label: str
    connector: Connector


def configured_sources(settings: SourceSettings) -> list[ConfiguredSource]:
    """The configured sources, from operator configuration only. Unconfigured sources are absent."""
    from theauditflow.connectors.drive import DriveConnector
    from theauditflow.connectors.folder import FolderConnector
    from theauditflow.connectors.nextcloud import NextcloudConnector

    out: list[ConfiguredSource] = []
    if (nc := settings.nextcloud_source()) is not None:
        c = NextcloudConnector(nc)
        out.append(ConfiguredSource("nextcloud", "nextcloud", f"Nextcloud {c.label}", c))
    if (drive := settings.drive_source()) is not None:
        d = DriveConnector(drive)
        out.append(ConfiguredSource("drive", "drive", f"Google Drive {d.label}", d))
    for folder in settings.folder_sources():
        f = FolderConnector(folder)
        out.append(ConfiguredSource(folder.name, "folder", f"Folder '{folder.path.name}'", f))
    return out


def build_connectors(settings: SourceSettings) -> list[Connector]:
    return [s.connector for s in configured_sources(settings)]
