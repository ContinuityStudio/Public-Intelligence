from __future__ import annotations

from pi_platform.connectors.arcgis_rest import ArcGISRestConnector
from pi_platform.connectors.file_drop import FileDropConnector


def connector_for(name: str, **kwargs):
    return {"arcgis_rest": ArcGISRestConnector, "file_drop": FileDropConnector}[name](**kwargs)
