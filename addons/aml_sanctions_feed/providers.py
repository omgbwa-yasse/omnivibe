"""Where the lists come from: `demo` (short fictitious lists, in each official format) or `official`."""
from __future__ import annotations

import requests

from addons.connectors.services import Provider, ProviderError, env

MAX_BYTES = 200 * 1024 * 1024
TIMEOUT = 120
SOURCES = {
    "un": ("Liste consolidée du Conseil de sécurité (ONU)",
           "https://scsanctions.un.org/resources/xml/en/consolidated.xml"),
    "eu": ("Liste consolidée des sanctions financières (UE)",
           "https://webgate.ec.europa.eu/fsd/fsf/public/files/xmlFullSanctionsList_1_1/content?token={token}"),
    "ofac": ("Liste SDN de l'OFAC (États-Unis)",
             "https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/SDN.XML"),
}

DEMO = {
    "un": b"""<?xml version="1.0" encoding="UTF-8"?>
<CONSOLIDATED_LIST dateGenerated="2026-12-20T00:00:00">
 <INDIVIDUALS>
  <INDIVIDUAL><DATAID>900001</DATAID><FIRST_NAME>ZORAN</FIRST_NAME><SECOND_NAME>FICTIVOV</SECOND_NAME>
   <REFERENCE_NUMBER>QDi.DEMO1</REFERENCE_NUMBER><NATIONALITY><VALUE>Demoland</VALUE></NATIONALITY>
   <INDIVIDUAL_ALIAS><ALIAS_NAME>Zoran Fiktivov</ALIAS_NAME></INDIVIDUAL_ALIAS>
   <INDIVIDUAL_DATE_OF_BIRTH><DATE>1971-03-14</DATE></INDIVIDUAL_DATE_OF_BIRTH></INDIVIDUAL>
  <INDIVIDUAL><DATAID>900002</DATAID><FIRST_NAME>AMADOU</FIRST_NAME><SECOND_NAME>EXEMPLE</SECOND_NAME>
   <THIRD_NAME>DEMO</THIRD_NAME><REFERENCE_NUMBER>QDi.DEMO2</REFERENCE_NUMBER></INDIVIDUAL>
 </INDIVIDUALS>
 <ENTITIES>
  <ENTITY><DATAID>900003</DATAID><FIRST_NAME>SOCIETE ECRAN FICTIVE SARL</FIRST_NAME>
   <REFERENCE_NUMBER>QDe.DEMO3</REFERENCE_NUMBER><ENTITY_ALIAS><ALIAS_NAME>SEF Demo</ALIAS_NAME></ENTITY_ALIAS></ENTITY>
 </ENTITIES>
</CONSOLIDATED_LIST>""",
    "eu": b"""<?xml version="1.0" encoding="UTF-8"?>
<export xmlns="http://eu.europa.ec/fpi/fsd/export" generationDate="2026-12-20T00:00:00">
 <sanctionEntity logicalId="990001" euReferenceNumber="EU.DEMO.1">
  <nameAlias wholeName="Karl Musterbeispiel"/><nameAlias wholeName="Karl Muster"/>
  <citizenship countryIso2Code="XX"/><birthdate birthdate="1965-08-02"/>
 </sanctionEntity>
 <sanctionEntity logicalId="990002" euReferenceNumber="EU.DEMO.2">
  <nameAlias wholeName="Fictional Shipping Demo Ltd"/>
 </sanctionEntity>
</export>""",
    "ofac": b"""<?xml version="1.0" standalone="yes"?>
<sdnList xmlns="https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/XML">
 <publshInformation><Publish_Date>12/20/2026</Publish_Date></publshInformation>
 <sdnEntry><uid>880001</uid><firstName>Johnny</firstName><lastName>SAMPLEMAN</lastName><sdnType>Individual</sdnType>
  <akaList><aka><firstName>John</firstName><lastName>SAMPLE</lastName></aka></akaList>
  <dateOfBirthList><dateOfBirthItem><dateOfBirth>1980-01-01</dateOfBirth></dateOfBirthItem></dateOfBirthList></sdnEntry>
 <sdnEntry><uid>880002</uid><lastName>DEMO TRADING FRONT CO</lastName><sdnType>Entity</sdnType></sdnEntry>
</sdnList>""",
}


class Demo(Provider):
    code, label, demo = "demo", "Démonstration (listes fictives)", True

    def fetch(self, code: str) -> tuple[bytes, str]:
        return DEMO[code], "démonstration"


class Official(Provider):
    code, label = "official", "Éditeurs officiels (ONU, UE, OFAC)"
    env = ("OMNI_EU_FSF_TOKEN",)    # only the EU list needs a (free) token

    def missing(self) -> list[str]:
        return []                   # UN and OFAC work without it; the EU update says what is missing

    def fetch(self, code: str) -> tuple[bytes, str]:
        url = SOURCES[code][1]
        if "{token}" in url:
            url = url.format(token=env("OMNI_EU_FSF_TOKEN"))
        with requests.get(url, timeout=TIMEOUT, stream=True, headers={"User-Agent": "Omni-sanctions-feed"}) as r:
            if r.status_code != 200:
                raise ProviderError(f"L'éditeur de la liste {code.upper()} a répondu {r.status_code}.")
            chunks, size = [], 0
            for c in r.iter_content(1 << 20):
                size += len(c)
                if size > MAX_BYTES:
                    raise ProviderError("Fichier trop gros.")
                chunks.append(c)
        return b"".join(chunks), r.headers.get("Last-Modified", "")

    def ping(self, entity_id: int) -> str:
        r = requests.head(SOURCES["un"][1], timeout=30, allow_redirects=True)
        return f"Liste de l'ONU joignable (HTTP {r.status_code})."


PROVIDERS = {"demo": Demo(), "official": Official()}
