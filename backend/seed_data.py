"""Seed the database with a *dense* investigative demo. Run:

    cd backend && python seed_data.py

Creates: 4 users, 12 cases, ~110 entities, ~180 connections, ~70 documents,
~120 timeline events, 5 source interviews with diarized transcripts.

Default logins:
    admin@investigateiq.test     / Admin1234567!
    lead@investigateiq.test      / Lead12345678!
    analyst@investigateiq.test   / Analy12345678!
    editor@investigateiq.test    / Editor12345678!
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import random
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sqlalchemy import select  # noqa: E402

from app.auth import hash_password  # noqa: E402
from app.database import AsyncSessionLocal, Base, engine  # noqa: E402
from app.models.connection import EntityConnection  # noqa: E402
from app.models.document import InvestigativeDocument  # noqa: E402
from app.models.entity import Entity  # noqa: E402
from app.models.investigation_case import InvestigationCase  # noqa: E402
from app.models.source_interview import SourceInterview  # noqa: E402
from app.models.timeline_event import TimelineEvent  # noqa: E402
from app.models.user import User  # noqa: E402


random.seed(42)
NOW = datetime.now(timezone.utc).replace(tzinfo=None)


def _utc_naive(dt: datetime) -> datetime:
    return dt.replace(tzinfo=None) if dt.tzinfo else dt


USERS = [
    {"email": "admin@investigateiq.test",    "password": "Admin1234567!",  "name": "Demo Admin",      "role": "admin"},
    {"email": "lead@investigateiq.test",     "password": "Lead12345678!",  "name": "Mara Esposito",   "role": "investigator"},
    {"email": "analyst@investigateiq.test",  "password": "Analy12345678!", "name": "Karim Boucetta",  "role": "analyst"},
    {"email": "editor@investigateiq.test",   "password": "Editor12345678!","name": "Lina Patel",      "role": "editor"},
]


# -------- Cases (12) --------
CASES = [
    {"title": "Sunset Holdings Procurement Fraud",
     "description": "Suspected kickback scheme in a $42M municipal-services procurement at Sunset Holdings LLC. Multiple whistleblower tips reference offshore wire activity through Geneva PBC.",
     "classification": "confidential", "tags": ["financial_fraud", "procurement", "active"]},
    {"title": "City Council Bribery Allegations",
     "description": "Two council members accepted consulting payments from a rezoning applicant ahead of a contested vote. Trail involves shell LLCs in Delaware and BVI.",
     "classification": "confidential", "tags": ["public_corruption", "city_council"]},
    {"title": "Pharma Trial Data Manipulation",
     "description": "FDA submission for a Phase III cardiovascular drug omits 19 serious adverse events; whistleblower from biostatistics team provided redacted SAS logs.",
     "classification": "restricted",   "tags": ["scientific_misconduct", "pharma", "FDA"]},
    {"title": "Offshore Shell Company Network",
     "description": "Cross-border investigation into a 30-entity shell network laundering real-estate proceeds across Geneva, BVI, and Wilmington.",
     "classification": "top_secret",   "tags": ["financial_fraud", "AML", "offshore"]},
    {"title": "Defense Contractor Bribery Probe",
     "description": "DOD subcontractor reimburses procurement officers via undisclosed honoraria; FOIA returns reveal calendar overlap with no-bid contract awards.",
     "classification": "confidential", "tags": ["public_corruption", "defense", "FOIA"]},
    {"title": "Hospital Billing Fraud Investigation",
     "description": "Suburban hospital network upcodes outpatient procedures for Medicare reimbursement. Relator suit pending; DOJ Civil Division opened a False Claims Act inquiry.",
     "classification": "restricted",   "tags": ["healthcare", "false_claims_act", "Medicare"]},
    {"title": "Algorithmic Hiring Discrimination",
     "description": "Whistleblower in an AI-recruiting unicorn alleges training data systematically downranks protected categories. EEOC review under way.",
     "classification": "restricted",   "tags": ["AI_ethics", "discrimination", "EEOC"]},
    {"title": "Crypto Mixer Money Trail",
     "description": "Tracing $18M proceeds of a 2024 DeFi exploit through a chain of mixers and OTC desks to two named OFAC-listed wallets.",
     "classification": "top_secret",   "tags": ["AML", "crypto", "OFAC"]},
    {"title": "University Endowment Self-Dealing",
     "description": "Trustees of a $4B endowment direct allocations to LP funds in which they hold undisclosed personal interests. Records obtained via state open-records law.",
     "classification": "confidential", "tags": ["public_corruption", "education"]},
    {"title": "Telecom Surveillance Misuse",
     "description": "Senior telecom employee resells geolocation data to a private investigator network. Two indictments pending.",
     "classification": "top_secret",   "tags": ["privacy", "data_misuse"]},
    {"title": "Construction Cartel Bid Rigging",
     "description": "Pattern of synchronised bids across five companies on $300M of state infrastructure tenders. DOJ Antitrust + state AG joint probe.",
     "classification": "confidential", "tags": ["antitrust", "infrastructure"]},
    {"title": "ESG Greenwashing Disclosures",
     "description": "Mid-cap energy firm's sustainability report inflates emission-reduction claims; internal audit memo contradicts public filings.",
     "classification": "restricted",   "tags": ["securities_fraud", "ESG", "SEC"]},
]


# -------- Entities per case --------
def _entities_for(ci: int):
    catalogue = {
        0: [  # Sunset Holdings
            ("Richard Caldwell", "person", "high", 42),
            ("Maya Okafor", "person", "medium", 18),
            ("Stefan Holloway", "person", "high", 27),
            ("Sunset Holdings LLC", "organization", "medium", 36),
            ("Pinnacle Procurement Partners", "organization", "high", 21),
            ("BlueRidge Municipal Services", "organization", "low", 14),
            ("Geneva Private Banking Centre", "location", "high", 19),
            ("Wilmington, DE", "location", "medium", 11),
            ("Wire #SH-2024-0317", "asset", "critical", 7),
            ("Wire #SH-2024-0419", "asset", "critical", 5),
            ("Memo PM-2025-11", "asset", "high", 9),
        ],
        1: [
            ("Councilor Beatriz Mendes", "person", "high", 31),
            ("Councilor Errol Whitcombe", "person", "high", 22),
            ("Mayor Hollis Trent", "person", "medium", 14),
            ("Devon Rezoning LLC", "organization", "high", 18),
            ("Greenstone Capital Partners", "organization", "medium", 14),
            ("Atrium Lobby Group", "organization", "low", 8),
            ("Riverside District Hall", "location", "low", 5),
            ("Honorarium Form 2782", "asset", "high", 6),
            ("Council Vote 2026-03-15", "event", "critical", 9),
        ],
        2: [
            ("Dr. Aishwarya Iyer", "person", "high", 28),
            ("Dr. Connor Bell", "person", "medium", 17),
            ("OrionPharm Therapeutics", "organization", "high", 33),
            ("FDA — CDER Division", "organization", "medium", 12),
            ("Trial CV-302 Site #12", "location", "high", 9),
            ("SAS Log Bundle (redacted)", "asset", "critical", 6),
            ("DSMB Report 2025-11", "asset", "high", 7),
        ],
        3: [
            ("Anastasia Petrov", "person", "critical", 24),
            ("Lars Brennstrom", "person", "high", 19),
            ("Ilya Voronin", "person", "high", 11),
            ("Helios Holdings BVI", "organization", "critical", 27),
            ("Aurora Trust Wilmington", "organization", "high", 22),
            ("Kontora Geneva SA", "organization", "high", 18),
            ("Sentinel Asset Mgmt", "organization", "medium", 13),
            ("Tortola, BVI", "location", "medium", 10),
            ("12 Avenue Pictet, Geneva", "location", "medium", 8),
            ("Wire bundle 2026-01-09", "asset", "critical", 9),
        ],
        4: [
            ("Major Trent Holloway (ret.)", "person", "high", 21),
            ("Yelena Park", "person", "medium", 13),
            ("Col. Marcus Ash", "person", "medium", 10),
            ("Sentinel Defense Systems", "organization", "high", 25),
            ("DOD Procurement Office 4-B", "organization", "medium", 17),
            ("Honorarium Disclosure Form 2782", "asset", "high", 6),
            ("No-bid Award NB-2025-0817", "asset", "high", 8),
        ],
        5: [
            ("Dr. Imani Wakeley", "person", "high", 19),
            ("Hospital CFO Travis Boyle", "person", "high", 22),
            ("Greater Suburban Health Network", "organization", "high", 31),
            ("Medicare CMS Region 5", "organization", "low", 9),
            ("CPT Code 99214 cluster", "asset", "high", 11),
            ("Whistleblower Affidavit 2025-12-14", "asset", "critical", 7),
        ],
        6: [
            ("Dr. Naomi Okeke", "person", "high", 18),
            ("Hiring VP Brett Kovacs", "person", "high", 14),
            ("PromoTalent AI Inc.", "organization", "high", 23),
            ("EEOC Field Office 7", "organization", "low", 6),
            ("Training Dataset v17", "asset", "critical", 9),
            ("Bias Audit Memo 2026-02", "asset", "high", 7),
        ],
        7: [  # Crypto mixer
            ("0xa11ce…BEEF", "asset", "critical", 31),
            ("0xb0bbb…CAFE", "asset", "critical", 27),
            ("Tornado Cash residue", "asset", "high", 18),
            ("OTC Desk — Helios Trades", "organization", "high", 19),
            ("ChainGate Compliance", "organization", "medium", 11),
            ("OFAC SDN List", "organization", "low", 5),
            ("DeFi Exploit 2024-08-11", "event", "critical", 14),
        ],
        8: [
            ("Trustee Walter Hines", "person", "high", 17),
            ("Trustee Karima Said", "person", "high", 13),
            ("Endowment Fund A-3", "organization", "high", 22),
            ("Hinge Capital LP", "organization", "high", 15),
            ("State Open-Records Office", "organization", "low", 7),
            ("LP Allocation 2025-Q4", "asset", "high", 9),
        ],
        9: [
            ("Senior Engineer Ravi Subramanian", "person", "high", 16),
            ("PI firm — Black Compass", "organization", "high", 14),
            ("MetroTel Networks", "organization", "high", 21),
            ("Geolocation Feed alpha", "asset", "critical", 11),
            ("Indictment 26-CR-204", "asset", "high", 7),
        ],
        10: [
            ("CEO Marlon Faria", "person", "high", 13),
            ("Project Manager Esme Hardy", "person", "medium", 11),
            ("Faria Construction LLC", "organization", "high", 18),
            ("Northpoint Infra Group", "organization", "high", 17),
            ("Sigma Roads Inc.", "organization", "medium", 14),
            ("State Tender RFI-2025-NS-91", "asset", "high", 9),
            ("DOJ Antitrust filing 2026-04", "event", "high", 6),
        ],
        11: [
            ("CSO Dana Brixton", "person", "high", 12),
            ("Cascade Energy Holdings", "organization", "high", 20),
            ("Sustainability Report 2025", "asset", "critical", 10),
            ("Internal Audit Memo IA-26-007", "asset", "critical", 8),
            ("SEC Enforcement Division", "organization", "low", 6),
        ],
    }
    return catalogue.get(ci, [])


def _connections_for(ents):
    """Build (from, to, type, confidence) — denser than v1: every person→2 orgs,
    every org→nearest location, every asset→best matching person, plus cross-person
    communication edges."""
    out = []
    persons = [e for e in ents if e.entity_type == "person"]
    orgs = [e for e in ents if e.entity_type == "organization"]
    locations = [e for e in ents if e.entity_type == "location"]
    assets = [e for e in ents if e.entity_type == "asset"]
    events = [e for e in ents if e.entity_type == "event"]

    for i, p in enumerate(persons):
        if orgs:
            primary = orgs[i % len(orgs)]
            out.append((p, primary, random.choice(["employed_by", "consults_for"]), random.randint(75, 95)))
            if len(orgs) > 1:
                secondary = orgs[(i + 1) % len(orgs)]
                out.append((p, secondary, random.choice(["owns", "directs"]), random.randint(55, 80)))
    for org in orgs[1:]:
        out.append((orgs[0], org, "transacts_with", random.randint(60, 90)))
    for loc in locations:
        if orgs:
            out.append((random.choice(orgs), loc, "operates_at", random.randint(60, 90)))
    for asset in assets:
        if persons:
            out.append((random.choice(persons), asset, "controls", random.randint(75, 99)))
        if orgs:
            out.append((random.choice(orgs), asset, "owns", random.randint(70, 90)))
    for ev in events:
        if persons:
            out.append((random.choice(persons), ev, "involved_in", random.randint(70, 92)))
    if len(persons) >= 2:
        for a, b in zip(persons, persons[1:]):
            out.append((a, b, "communicated_with", random.randint(60, 88)))
    return out


# -------- Document templates --------
DOC_TEMPLATES = [
    ("SH-Procurement-Memo-2025-11.pdf",       "court_filing",        "amber", 17, "Internal procurement-review memo flagging unusual wire authorizations totalling $2.4M to Geneva PBC."),
    ("FOIA-Response-Q1-2026.pdf",             "public_record",       "white", 42, "FOIA response containing redacted procurement award records and calendar entries for council members."),
    ("Whistleblower-Affidavit-Caldwell.pdf",  "interview_transcript","red",   9,  "Signed affidavit from a procurement officer alleging instructions to split invoices below audit threshold."),
    ("SEC-Schedule-13G-Helios.pdf",           "financial_record",    "amber", 14, "Schedule 13G filing showing Helios Holdings BVI accumulating a 7.8% stake in a Wilmington trust."),
    ("Council-Vote-Transcript-2026-03-15.pdf","court_filing",        "white", 28, "Transcript of contested rezoning vote with notable abstentions from councilors Mendes and Whitcombe."),
    ("Trial-CV302-Adverse-Events.csv",        "financial_record",    "red",   1,  "Raw CSV of adverse events filtered by site, including 19 entries flagged 'pending re-classification'."),
    ("BankWire-Trace-SH-0317.pdf",            "financial_record",    "red",   5,  "SWIFT MT103 trace for wire #SH-2024-0317 routing through correspondent Bank of New York Mellon."),
    ("FDA-Form-1571-OrionPharm.pdf",          "public_record",       "amber", 6,  "FDA IND application form referencing CV-302 protocol amendments."),
    ("Calendar-Council-Mendes-2026.ics",      "leaked_doc",          "red",   1,  "iCal export showing repeated meetings with Devon Rezoning LLC counsel in the 30 days preceding the vote."),
    ("Email-Sentinel-Honoraria.eml",          "correspondence",      "amber", 1,  "Email thread arranging $14k honoraria payments to two DOD procurement officers, framed as 'speaker fees'."),
    ("Hospital-99214-Audit-Sample.xlsx",      "financial_record",    "amber", 1,  "Sample of 1,200 outpatient claims showing CPT 99214 upcoding cluster around fiscal quarter-end."),
    ("PromoTalent-Bias-Audit-2026-02.pdf",    "leaked_doc",          "red",   18, "Internal data-science memo concluding training pipeline systematically downranks protected categories."),
    ("ChainGate-Tx-Bundle-2024-08.json",      "financial_record",    "amber", 1,  "Curated bundle of on-chain transactions linking exploit wallet to OFAC-listed SDN address."),
    ("Endowment-LP-Allocations-2025Q4.xlsx",  "leaked_doc",          "red",   3,  "Spreadsheet of LP commitments with redactions over personal-interest disclosures."),
    ("MetroTel-Geolocation-Subpoena.pdf",     "court_filing",        "amber", 22, "Subpoena response to law-enforcement query referencing the resale of subscriber location pings."),
    ("RFI-2025-NS-91-Bid-Comparison.pdf",     "public_record",       "white", 14, "Synchronous-bid analysis across five contractors with delta-of-bid < 1.4%."),
    ("Cascade-IA-Memo-IA-26-007.pdf",         "leaked_doc",          "red",   11, "Internal audit memo concluding emissions-reduction methodology overstates baseline by ~38%."),
    ("SourceProtect-PGP-Signed.txt",          "correspondence",      "amber", 1,  "Signed PGP message acknowledging receipt of source documents and outlining contact protocol."),
]


# -------- Timeline templates --------
TIMELINE_TEMPLATES = {
    0: [
        ("2025-11-08", "low",      "Initial source contact — anonymous tip received via SecureDrop"),
        ("2026-02-04", "high",     "Cross-referenced shell entity to PEP database hit"),
        ("2026-03-15", "high",     "Whistleblower complaint filed with SEC"),
        ("2026-03-22", "critical", "$2.4M wire transfer to offshore account"),
        ("2026-03-28", "medium",   "FOIA response confirms procurement contract anomalies"),
        ("2026-05-02", "high",     "Second whistleblower comes forward with internal Slack archives"),
        ("2026-05-15", "critical", "SEC Enforcement Division opens formal inquiry — public docket"),
    ],
    1: [
        ("2025-12-01", "medium",   "Devon Rezoning LLC registered in Delaware"),
        ("2026-01-12", "high",     "Councilor Mendes adds rezoning hearing to consent agenda"),
        ("2026-02-04", "high",     "Honorarium payments deposited to councilor LLCs"),
        ("2026-03-15", "critical", "Contested rezoning vote — 4-3 in favour with 2 abstentions"),
        ("2026-04-22", "high",     "State ethics complaint filed by minority council bloc"),
    ],
    2: [
        ("2025-09-04", "low",      "CV-302 Phase III enrollment closes"),
        ("2025-11-30", "high",     "DSMB flags 6 unresolved adverse events at Site #12"),
        ("2026-01-15", "high",     "OrionPharm submits NDA to FDA"),
        ("2026-03-01", "critical", "Whistleblower forwards redacted SAS logs to InvestigateIQ"),
        ("2026-04-12", "high",     "FDA requests re-analysis of adverse-event reconciliation"),
    ],
    3: [
        ("2024-06-01", "low",      "Helios Holdings BVI incorporated"),
        ("2025-03-22", "medium",   "Aurora Trust files amended ownership statement"),
        ("2026-01-09", "high",     "$8.7M wire chain traced from Tortola to 12 Avenue Pictet"),
        ("2026-02-14", "high",     "Kontora Geneva SA fails sanctions screening"),
        ("2026-04-30", "critical", "Swiss FINMA opens 30-day money-laundering review"),
    ],
    4: [
        ("2025-08-19", "medium",   "DOD awards no-bid contract to Sentinel Defense Systems"),
        ("2025-09-10", "high",     "Honorarium payments cleared via Form 2782 (undisclosed)"),
        ("2026-02-03", "high",     "Calendar overlap identified between contract award and honoraria"),
        ("2026-04-18", "critical", "DOD IG launches formal audit"),
    ],
    5: [
        ("2025-10-01", "low",      "Internal compliance flags CPT 99214 spike in pediatric outpatient"),
        ("2025-12-14", "high",     "Whistleblower CFO assistant resigns, retains relator counsel"),
        ("2026-02-22", "high",     "Statistical sampling shows 18% upcoding over baseline"),
        ("2026-05-08", "critical", "DOJ Civil Division opens False Claims Act inquiry"),
    ],
    6: [
        ("2025-10-15", "medium",   "Whistleblower forwards internal bias-audit memo to InvestigateIQ"),
        ("2026-01-30", "high",     "Re-running model on synthetic data confirms downranking"),
        ("2026-03-12", "high",     "EEOC opens preliminary investigation"),
        ("2026-04-26", "critical", "Three plaintiffs file class action — Northern District"),
    ],
    7: [
        ("2024-08-11", "critical", "DeFi exploit drains $18M from Lattice Protocol"),
        ("2024-08-13", "high",     "Funds laundered through Tornado Cash residue"),
        ("2024-12-04", "high",     "ChainGate flags repeat counterparty pattern"),
        ("2025-09-22", "high",     "Two wallets matched against OFAC SDN list"),
        ("2026-03-08", "critical", "OFAC issues designation notice"),
    ],
    8: [
        ("2024-04-18", "low",      "Endowment Trustee Hines appointed"),
        ("2025-01-22", "medium",   "Open-records request returns trustee LP holdings"),
        ("2025-10-09", "high",     "Allocation to Hinge Capital LP cleared without Hines recusal"),
        ("2026-02-04", "critical", "State AG opens conflicts-of-interest review"),
    ],
    9: [
        ("2025-06-14", "medium",   "Engineer raises concern internally about feed alpha"),
        ("2025-11-30", "high",     "External counsel issues preservation notice to MetroTel"),
        ("2026-02-21", "critical", "Indictment 26-CR-204 unsealed in Eastern District"),
    ],
    10: [
        ("2025-05-30", "low",      "RFI-2025-NS-91 issued by state DOT"),
        ("2025-09-15", "medium",   "Synchronous bid pattern flagged by automated review"),
        ("2026-01-18", "high",     "DOJ Antitrust subpoenas Sigma Roads + Northpoint"),
        ("2026-04-04", "critical", "Civil complaint filed; consent-decree negotiations begin"),
    ],
    11: [
        ("2025-04-22", "low",      "Cascade publishes Sustainability Report 2025"),
        ("2025-12-01", "high",     "Internal Audit Memo IA-26-007 circulated to CFO"),
        ("2026-03-30", "critical", "SEC Enforcement Division requests comment letter response"),
    ],
}


def _fake_ocr(t):
    return (
        f"{t['filename']}\n\n"
        f"Document type: {t['doc_type']}.\n"
        f"TLP: {t['tlp']}.\nPages: {t['pages']}.\n\n"
        f"{t['summary']}\n\n"
        f"-- synthesized OCR preview for demo --"
    )


VOICE_INTERVIEWS = [
    (0, "REDACTED-SOURCE-1", [
        ("Interviewer", "How did you first notice the wire splitting?"),
        ("Source",      "Caldwell asked me to break the $2.4M into three transactions, each just under the threshold."),
        ("Interviewer", "Which threshold?"),
        ("Source",      "The audit-mandated review at $750k. Anything below skips committee."),
        ("Interviewer", "Do you have documents that prove it?"),
        ("Source",      "I kept the original procurement memo. It's dated November 8th."),
    ]),
    (2, "REDACTED-SOURCE-2", [
        ("Interviewer", "Walk me through the SAS log redactions."),
        ("Source",      "I removed names and patient IDs. The adverse-event flags are intact."),
        ("Interviewer", "How many events were re-classified before submission?"),
        ("Source",      "Nineteen. Six were graded as serious. All gone from the final dataset."),
    ]),
    (3, "REDACTED-SOURCE-3", [
        ("Interviewer", "Who controls Helios Holdings BVI day-to-day?"),
        ("Source",      "Petrov on paper. Lars handles the Geneva relationship."),
        ("Interviewer", "Bank?"),
        ("Source",      "Kontora Geneva SA. Always wire chains through Tortola first."),
    ]),
    (6, "REDACTED-SOURCE-4", [
        ("Interviewer", "What was missing from the public bias audit?"),
        ("Source",      "The cohort breakdown by zip-code, and the gender-flip experiment."),
        ("Interviewer", "And the leaked memo confirms that?"),
        ("Source",      "Word for word. Section 4 of IA-26-007."),
    ]),
    (10, "REDACTED-SOURCE-5", [
        ("Interviewer", "How synchronised were the bids?"),
        ("Source",      "All five within 1.4% on the headline number. Even the alternates lined up."),
        ("Interviewer", "Who coordinated?"),
        ("Source",      "Faria's PM, Esme, but the calls went through a phone Sigma issued."),
    ]),
]


async def _reset_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)


async def seed():
    await _reset_tables()

    async with AsyncSessionLocal() as db:
        # 1) Users
        users: dict[str, User] = {}
        for u in USERS:
            user = User(
                email=u["email"],
                hashed_password=hash_password(u["password"]),
                full_name=u["name"],
                role=u["role"],
                is_active=True,
            )
            db.add(user)
            users[u["role"]] = user
        await db.commit()
        for u in users.values():
            await db.refresh(u)
        admin = users["admin"]
        lead = users["investigator"]

        # 2) Cases
        case_models = []
        for i, c in enumerate(CASES):
            opened = _utc_naive(NOW - timedelta(days=120 + i * 13))
            case = InvestigationCase(
                title=c["title"], description=c["description"],
                status="active", classification=c["classification"],
                lead_investigator_id=lead.id, created_by_id=admin.id,
                created_at=opened, updated_at=opened,
            )
            case.set_tags(c["tags"])
            db.add(case)
            case_models.append(case)
        await db.commit()
        for c in case_models:
            await db.refresh(c)

        # 3) Entities
        all_entities = []
        for ci, c in enumerate(case_models):
            ents = []
            for name, etype, risk, mentions in _entities_for(ci):
                e = Entity(
                    case_id=c.id, canonical_name=name, entity_type=etype,
                    risk_level=risk, mention_count=mentions,
                    created_at=_utc_naive(c.created_at + timedelta(days=random.randint(1, 30))),
                )
                e.set_aliases([name.split()[0]] if " " in name else [])
                db.add(e)
                ents.append(e)
            all_entities.append(ents)
        await db.commit()
        for case_ents in all_entities:
            for e in case_ents:
                await db.refresh(e)

        # 4) Connections
        for ci, c in enumerate(case_models):
            for from_e, to_e, conn_type, conf in _connections_for(all_entities[ci]):
                conn = EntityConnection(
                    case_id=c.id, from_entity_id=from_e.id, to_entity_id=to_e.id,
                    connection_type=conn_type, confidence=conf,
                    created_at=_utc_naive(c.created_at + timedelta(days=random.randint(7, 60))),
                )
                conn.set_evidence_docs([])
                db.add(conn)
        await db.commit()

        # 5) Documents
        for ci, c in enumerate(case_models):
            picks = random.sample(DOC_TEMPLATES, k=min(6, len(DOC_TEMPLATES)))
            running_used = 0
            for fname, doc_type, tlp, pages, summary in picks:
                fake_bytes = f"DEMO::{c.id}::{fname}::{random.random()}".encode()
                sha = hashlib.sha256(fake_bytes).hexdigest()
                size = random.randint(120_000, 8_400_000)
                running_used += size
                doc = InvestigativeDocument(
                    case_id=c.id, filename=fname,
                    content_type="application/pdf" if fname.endswith(".pdf") else "application/octet-stream",
                    doc_type=doc_type, file_size_bytes=size, page_count=pages,
                    language_detected="en",
                    ocr_text=_fake_ocr({"filename": fname, "doc_type": doc_type, "tlp": tlp, "pages": pages, "summary": summary}),
                    source_credibility_score=random.randint(55, 92),
                    tlp_classification=tlp, ingestion_status="extracted",
                    blob_uri=f"demo-blob://{c.id}/{sha}", sha256_hash=sha,
                    uploaded_by_id=lead.id,
                    created_at=_utc_naive(c.created_at + timedelta(days=random.randint(3, 60))),
                )
                ents_for_case = [e.canonical_name for e in all_entities[ci]]
                doc.set_entities({
                    "persons":       [e for e in ents_for_case if " " in e and e.split()[0][0].isupper()][:3],
                    "organizations": [e for e in ents_for_case if any(k in e for k in ("LLC", "Inc", "Partners", "Holdings", "Network", "Group"))][:3],
                    "locations":     [e for e in ents_for_case if any(k in e for k in (",", "Geneva", "BVI", "Avenue", "Office"))][:2],
                    "amounts":       ["$2,400,000", "$14,000"] if "Procurement" in c.title else (["$8,700,000"] if "Offshore" in c.title else []),
                    "dates":         ["2026-03-15"],
                    "legal_references": [],
                })
                db.add(doc)
            c.storage_used_bytes = running_used
        await db.commit()

        # 6) Timeline events
        for ci, c in enumerate(case_models):
            for d_str, sig, desc in TIMELINE_TEMPLATES.get(ci, []):
                ev = TimelineEvent(
                    case_id=c.id, event_date=date.fromisoformat(d_str),
                    description=desc, significance=sig,
                    created_at=_utc_naive(c.created_at + timedelta(days=random.randint(1, 90))),
                )
                ev.set_entity_ids([str(e.id) for e in random.sample(all_entities[ci], k=min(2, len(all_entities[ci])))])
                ev.set_document_ids([])
                db.add(ev)
        await db.commit()

        # 7) Source interviews
        for case_idx, _src, segments in VOICE_INTERVIEWS:
            case_obj = case_models[case_idx]
            transcript = "\n".join(f"{spk}: {txt}" for spk, txt in segments)
            si = SourceInterview(
                case_id=case_obj.id,
                interviewer_id=lead.id, source_id=None,
                voice_transcript=transcript, transcript_status="completed",
                provider="deepinfra", model="openai/whisper-large-v3",
                speaker_count=len({spk for spk, _ in segments}),
                protection_level="anonymous", is_redacted="true",
                voice_file_url=None,
                diarized_segments=[
                    {"speaker": spk, "text": txt, "order": i, "ts_start": i * 4.0, "ts_end": (i + 1) * 4.0}
                    for i, (spk, txt) in enumerate(segments)
                ],
                created_at=_utc_naive(case_obj.created_at + timedelta(days=14)),
            )
            db.add(si)
        await db.commit()

        # Summary
        async def _count(model):
            r = await db.execute(select(model))
            return len(r.scalars().all())

        print(json.dumps({
            "users":             await _count(User),
            "cases":             await _count(InvestigationCase),
            "entities":          await _count(Entity),
            "documents":         await _count(InvestigativeDocument),
            "connections":       await _count(EntityConnection),
            "timeline_events":   await _count(TimelineEvent),
            "source_interviews": await _count(SourceInterview),
            "login": {u["role"]: f"{u['email']} / {u['password']}" for u in USERS},
        }, indent=2))


if __name__ == "__main__":
    asyncio.run(seed())
