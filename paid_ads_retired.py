#!/usr/bin/env python3
"""Paid ads were retired from the dashboard on Dec 28, 2026 at the owner's request.

strip(data)    removes paid-ads blocks; called by regen_outputs so they cannot come back.
problems(data, renderers) lists anything left over; used by the pre-publish gate.
In-app ad delivery and ad-partner (Ionic) revenue are NOT paid ads and stay.
"""
import json, re

TOP_KEYS = ("googleAdsSummary", "metaAdsSummary", "metaCampaignContext", "rokuAdsSummary", "adSuccessSummary")
SOURCE_KEYS = ("googleAds", "metaAds", "rokuAds", "Google Ads", "Meta Ads", "Roku Ads")
EMPTY_KEYS = ("google-ads-devices", "google-ads-actions", "meta-ads-campaigns", "meta-ads-gender", "meta-ads-age")
PROSE = re.compile(r"google ads|meta ads|meta-only|\bmeta\b(?=[ ,.;)'])|roku ads|forge one|nathan|"
                   r"paid.acquisition verdict|are paid ads|cost per install", re.I)
DOM = re.compile(r"id=\\?[\"'](google|meta)-ads\\?[\"']|#(google|meta)-ads\b|function render(Google|Meta)Ads")
# internal run records that no page displays
NOT_DISPLAYED = {"audit", "auditStatus", "auditNotes"}


def strip(data):
    for k in TOP_KEYS:
        data.pop(k, None)
    if isinstance(data.get("plainEnglishSummary"), dict):
        data["plainEnglishSummary"].pop("paidAcquisitionAssessment", None)
    for block in ("sourceStatus", "sourceStatuses", "connectorStatus"):
        for k in SOURCE_KEYS:
            (data.get(block) or {}).pop(k, None)
    for k in EMPTY_KEYS:
        (data.get("emptyStateMessages") or {}).pop(k, None)
    return data


def _strings(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _strings(v, f"{path}.{k}" if path else k)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _strings(v, f"{path}[{i}]")
    elif isinstance(node, str):
        yield path, node


def problems(data, renderers=None):
    out = [f"payload still has {k}" for k in TOP_KEYS if k in data]
    if "paidAcquisitionAssessment" in (data.get("plainEnglishSummary") or {}):
        out.append("plainEnglishSummary still has paidAcquisitionAssessment")
    for path, s in _strings({k: v for k, v in data.items() if k not in NOT_DISPLAYED and k not in TOP_KEYS}):
        m = PROSE.search(s)
        if m:
            out.append(f"{path}: '{s[max(0, m.start() - 40):m.end() + 40]}'")
    for name, text in (renderers or {}).items():
        m = DOM.search(text)
        if m:
            out.append(f"{name}: {m.group(0)}")
    return out


if __name__ == "__main__":
    print(json.dumps(problems(json.load(open("dashboard-data.json"))), indent=1))
