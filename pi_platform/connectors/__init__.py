from __future__ import annotations

from pi_platform.connectors.arcgis_rest import ArcGISRestConnector
from pi_platform.connectors.ckan import CkanConnector
from pi_platform.connectors.file_drop import FileDropConnector
from pi_platform.connectors.ocds import OcdsConnector

CONNECTORS = {
    "arcgis_rest": ArcGISRestConnector,
    "ckan": CkanConnector,
    "file_drop": FileDropConnector,
    "ocds": OcdsConnector,
}


def connector_for(name: str, **kwargs):
    return CONNECTORS[name](**kwargs)
