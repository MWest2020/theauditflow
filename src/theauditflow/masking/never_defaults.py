"""The built-in never-mask list for the recogniser layer (ADR 0014): generic role, group and pronoun
words the recogniser takes for a person. Tuned on two lab companies (saas-40, municipality) and frozen
before the held-out company was measured (docs/reference/eval-2026-12-26-pseudonymisation.md). Applied
next to the workspace's own list, on whole spans only, never to dictionary or pattern spans. No names.
"""

from __future__ import annotations

VERSION = "never-defaults-1"

_EN = """
employee employees staff staff member staff members new employee new employees member members colleague colleagues
person people persons someone anyone everyone nobody you we us our each of us user users customer customers
customer contact client clients supplier suppliers vendor visitor visitors unauthorised visitor guest guests
manager managers line manager owner owners information owner information owners risk owner risk owners
system owner process owner data owner asset owner ceo cfo cto coo ciso cio dpo board director directors
management head of engineering head of it hr lead hr manager security officer information security officer
privacy officer data protection officer incident lead incident manager engineer engineers administrator
administrators developer developers auditor auditors internal auditor reporter reporters leaver leavers
joiner joiners contractor contractors attendee attendees participant participants chair chairperson secretary
recipient recipients reader readers name names named person attacker team team lead team leader
"""
_NL = """
medewerker medewerkers nieuwe medewerker nieuwe medewerkers vaste medewerkers tijdelijke medewerkers collega
collega's persoon personen iemand niemand iedereen gebruiker gebruikers klant klanten leverancier leveranciers
bezoeker bezoekers gast gasten inwoner inwoners burger burgers ondernemer ondernemers melder melders
leidinggevende leidinggevenden manager managers eigenaar eigenaren informatie-eigenaar informatie-eigenaren
systeemeigenaar procesbeheerder risico-eigenaar directie directeur directeuren bestuur bestuurder bestuurders
voorzitter secretaris notulist deelnemer deelnemers aanwezigen aanwezige functionaris
functionaris gegevensbescherming fg ciso cio privacy officer security officer beveiligingsfunctionaris
teamleider teamleider ict teamleiders afdelingshoofd afdelingshoofden gemeentesecretaris wethouder
burgemeester griffier auditor auditors interne auditor onafhankelijke deskundige ingehuurde kracht
ingehuurde krachten uitzendkracht uitzendkrachten stagiair stagiairs verantwoordelijke beheerder beheerders
applicatiebeheerder functioneel beheerder naam namen
"""
_ARTICLES = ("de ", "het ", "een ", "the ", "a ", "an ", "our ", "onze ", "ons ", "alle ", "all ", "each ", "elke ")


def _lines(block: str) -> set[str]:
    # one term per line or, within a line, the multi-word terms are kept by the explicit phrases below
    return {w for w in block.split() if w}


# Multi-word terms, as phrases.
_PHRASES = {
    "staff member", "staff members", "new employee", "new employees", "each of us", "customer contact",
    "unauthorised visitor", "line manager", "information owner", "information owners", "risk owner",
    "risk owners", "system owner", "process owner", "data owner", "asset owner", "head of engineering",
    "head of it", "hr lead", "hr manager", "security officer", "information security officer",
    "privacy officer", "data protection officer", "incident lead", "incident manager", "internal auditor",
    "named person", "team lead", "team leader", "nieuwe medewerker", "nieuwe medewerkers", "vaste medewerkers",
    "tijdelijke medewerkers", "functionaris gegevensbescherming", "teamleider ict", "interne auditor",
    "onafhankelijke deskundige", "ingehuurde kracht", "ingehuurde krachten", "functioneel beheerder",
    "nieuwe medewerker of ingehuurde kracht", "vaste en tijdelijke medewerkers",
}  # fmt: skip

TERMS: frozenset[str] = frozenset(_lines(_EN) | _lines(_NL) | _PHRASES)


def strip_article(normalised_text: str) -> str:
    for a in _ARTICLES:
        if normalised_text.startswith(a):
            return normalised_text[len(a) :]
    return normalised_text
