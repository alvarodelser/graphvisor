"""Pure enrichment helpers."""

import numpy as np

from app.enrichment.concept_grounding import MIN_RADIUS, ground
from app.enrichment.doc_embedding import document_text
from app.enrichment.metadata import extract_info


def test_extract_info_like_old_filename_parser():
    assert extract_info("Mismatch repair in E coli-1998") == ("Mismatch repair in E coli", 1998)
    assert extract_info("PMC123456") == ("PMC123456", None)


def test_document_text():
    assert document_text("T", "A", 2020) == "T\nA"
    assert document_text(None, "", 2020) == "Untitled document (2020)"


def test_ground_places_concepts_at_their_documents():
    rng = np.random.default_rng(0)
    docs = rng.normal(size=(6, 8))
    concepts = rng.normal(size=(2, 8))
    doc_2d, grounding = ground(docs, concepts, [[0, 1, 1], [5]])
    assert doc_2d.shape == (6, 2)
    assert grounding[1][2] == MIN_RADIUS  # single document -> floor radius
    assert grounding[0][2] > 0
