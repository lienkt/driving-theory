"""Every constraint of the law and sign tables (ADR-004) rejects bad data. Needs Postgres.

Placeholder data only: codes and keys look like the real ones, nothing else is real content.
"""

from datetime import date

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    AssetSource,
    Language,
    LegalAct,
    LegalProvision,
    LegalProvisionText,
    LessonProvision,
    LessonSign,
    LessonSignRole,
    Option,
    PanelEffect,
    PanelUse,
    ProvisionKind,
    ProvisionReference,
    QuestionSign,
    Sign,
    SignAsset,
    SignCategory,
    SignKind,
    SignRelation,
    SignRelationKind,
    Term,
)
from tests.db.factories import (
    make_act,
    make_asset,
    make_category,
    make_chapter,
    make_law_reference,
    make_lesson,
    make_option,
    make_provision,
    make_question,
    make_sign,
)


def assert_flush_fails(session: Session, constraint: str) -> None:
    with pytest.raises(IntegrityError) as info:
        session.flush()
    assert constraint in str(info.value)


def delete_row(session: Session, table: str, row_id: int) -> None:
    session.execute(text(f"DELETE FROM {table} WHERE id = :id"), {"id": row_id})


# --- legal_act -----------------------------------------------------------------------------


def test_act_defaults(db_session: Session) -> None:
    act = make_act(db_session)
    db_session.refresh(act)
    assert act.region is None  # federal
    assert act.verified is False


@pytest.mark.parametrize("key", ["Code-2024", "code 2024", "code_2024", "-code", ""])
def test_act_key_must_be_kebab_case(db_session: Session, key: str) -> None:
    db_session.add(LegalAct(key=key, signed_on=date(2024, 6, 3)))
    assert_flush_fails(db_session, "ck_legal_act_key_kebab_case")


@pytest.mark.parametrize("numac", ["123", "2024-005817", "20240058170", "abcdefghij"])
def test_act_numac_has_ten_digits(db_session: Session, numac: str) -> None:
    db_session.add(LegalAct(key="code-2024", signed_on=date(2024, 6, 3), numac=numac))
    assert_flush_fails(db_session, "ck_legal_act_numac_format")


def test_act_numac_is_unique(db_session: Session) -> None:
    db_session.add(LegalAct(key="a", signed_on=date(2024, 6, 3), numac="2024005817"))
    db_session.flush()
    db_session.add(LegalAct(key="b", signed_on=date(2024, 6, 3), numac="2024005817"))
    assert_flush_fails(db_session, "uq_legal_act_numac")


def test_act_period_ends_after_it_starts(db_session: Session) -> None:
    act = make_act(db_session)
    act.in_force_from = date(2027, 6, 1)
    act.in_force_until = date(2027, 6, 1)
    assert_flush_fails(db_session, "ck_legal_act_in_force_period")


def test_act_cannot_replace_itself(db_session: Session) -> None:
    act = make_act(db_session)
    act.replaced_by_id = act.id
    assert_flush_fails(db_session, "ck_legal_act_not_replaced_by_itself")


def test_act_that_replaces_another_cannot_be_deleted(db_session: Session) -> None:
    new = make_act(db_session, key="code-2024")
    old = make_act(db_session, key="kb-1975")
    old.replaced_by_id = new.id
    db_session.flush()
    with pytest.raises(IntegrityError, match="fk_legal_act_replaced_by_id_legal_act"):
        delete_row(db_session, "legal_act", new.id)


# --- legal_provision -----------------------------------------------------------------------


def test_provision_parent_must_be_in_the_same_act(db_session: Session) -> None:
    chapter = make_provision(
        db_session, make_act(db_session, key="kb-1975"), key="ch-1", kind=ProvisionKind.CHAPTER
    )
    other_act = make_act(db_session, key="code-2024")
    db_session.add(
        LegalProvision(
            act_id=other_act.id,
            parent_id=chapter.id,
            kind=ProvisionKind.ARTICLE,
            number="1",
            key="art-1",
            position=1,
        )
    )
    assert_flush_fails(db_session, "fk_legal_provision_act_id_legal_provision")


def test_provision_key_is_unique_within_an_act_only(db_session: Session) -> None:
    first, second = make_act(db_session, key="kb-1975"), make_act(db_session, key="code-2024")
    make_provision(db_session, first, key="art-10", position=1)
    make_provision(db_session, second, key="art-10", position=1)  # another act: allowed
    db_session.add(
        LegalProvision(
            act_id=first.id, kind=ProvisionKind.ARTICLE, number="10", key="art-10", position=2
        )
    )
    assert_flush_fails(db_session, "uq_legal_provision_act_id_key")


def test_provision_position_is_unique_within_an_act(db_session: Session) -> None:
    act = make_act(db_session)
    make_provision(db_session, act, key="art-10", position=1)
    db_session.add(
        LegalProvision(
            act_id=act.id, kind=ProvisionKind.ARTICLE, number="11", key="art-11", position=1
        )
    )
    assert_flush_fails(db_session, "uq_legal_provision_act_id_position")


@pytest.mark.parametrize("key", ["Art-10", "art 10", "art_10", "art-10.", ".art-10", "art..10"])
def test_provision_key_format(db_session: Session, key: str) -> None:
    db_session.add(
        LegalProvision(
            act_id=make_act(db_session).id,
            kind=ProvisionKind.ARTICLE,
            number="10",
            key=key,
            position=1,
        )
    )
    assert_flush_fails(db_session, "ck_legal_provision_key_format")


@pytest.mark.parametrize("key", ["art-10", "art-10.p-1.pt-3", "art-2.g-i.pt-14", "annex-1"])
def test_provision_key_accepts_citation_paths(db_session: Session, key: str) -> None:
    assert make_provision(db_session, make_act(db_session), key=key).id is not None


def test_provision_number_cannot_be_empty(db_session: Session) -> None:
    db_session.add(
        LegalProvision(
            act_id=make_act(db_session).id,
            kind=ProvisionKind.ARTICLE,
            number="",
            key="art-10",
            position=1,
        )
    )
    assert_flush_fails(db_session, "ck_legal_provision_number_not_empty")


def test_provision_cannot_be_its_own_parent(db_session: Session) -> None:
    provision = make_provision(db_session, make_act(db_session))
    provision.parent_id = provision.id
    assert_flush_fails(db_session, "ck_legal_provision_not_its_own_parent")


def test_deleting_a_provision_deletes_its_children_and_texts(db_session: Session) -> None:
    act = make_act(db_session)
    article = make_provision(db_session, act, key="art-10", position=1)
    paragraph = make_provision(
        db_session,
        act,
        key="art-10.p-1",
        position=2,
        kind=ProvisionKind.PARAGRAPH,
        number="1",
        parent=article,
    )
    db_session.add(LegalProvisionText(provision_id=paragraph.id, lang=Language.EN, heading="h"))
    db_session.flush()

    delete_row(db_session, "legal_provision", article.id)
    db_session.expire_all()

    assert db_session.scalar(select(LegalProvision).where(LegalProvision.act_id == act.id)) is None
    assert db_session.execute(text("SELECT count(*) FROM legal_provision_text")).scalar() == 0


# --- legal_provision_text ------------------------------------------------------------------


@pytest.fixture
def provision(db_session: Session) -> LegalProvision:
    return make_provision(db_session, make_act(db_session))


def test_provision_text_needs_a_heading_or_a_body(
    db_session: Session, provision: LegalProvision
) -> None:
    db_session.add(LegalProvisionText(provision_id=provision.id, lang=Language.FR))
    assert_flush_fails(db_session, "ck_legal_provision_text_heading_or_body")


def test_official_wording_is_never_stored_in_english(
    db_session: Session, provision: LegalProvision
) -> None:
    db_session.add(
        LegalProvisionText(
            provision_id=provision.id, lang=Language.EN, body="text", source_url="https://x"
        )
    )
    assert_flush_fails(db_session, "ck_legal_provision_text_no_official_body_in_en")


def test_official_wording_needs_its_source(db_session: Session, provision: LegalProvision) -> None:
    db_session.add(LegalProvisionText(provision_id=provision.id, lang=Language.FR, body="texte"))
    assert_flush_fails(db_session, "ck_legal_provision_text_body_has_source")


def test_headings_in_every_language_and_wording_in_fr_and_nl(
    db_session: Session, provision: LegalProvision
) -> None:
    db_session.add_all(
        [
            LegalProvisionText(provision_id=provision.id, lang=Language.EN, heading="Heading"),
            LegalProvisionText(
                provision_id=provision.id,
                lang=Language.FR,
                heading="Titre",
                body="texte",
                source_url="https://example.invalid/moniteur",
            ),
        ]
    )
    db_session.flush()


# --- provision_reference and term ------------------------------------------------------------


def test_reference_needs_a_target(db_session: Session, provision: LegalProvision) -> None:
    db_session.add(ProvisionReference(from_provision_id=provision.id))
    assert_flush_fails(db_session, "ck_provision_reference_one_target")


def test_reference_has_only_one_target(db_session: Session, provision: LegalProvision) -> None:
    other = make_provision(db_session, make_act(db_session, key="kb-1975"))
    db_session.add(
        ProvisionReference(
            from_provision_id=provision.id, to_provision_id=other.id, to_act_id=other.act_id
        )
    )
    assert_flush_fails(db_session, "ck_provision_reference_one_target")


def test_reference_cannot_point_to_itself(db_session: Session, provision: LegalProvision) -> None:
    db_session.add(ProvisionReference(from_provision_id=provision.id, to_provision_id=provision.id))
    assert_flush_fails(db_session, "ck_provision_reference_not_to_itself")


def test_provision_defining_a_term_cannot_be_deleted(
    db_session: Session, provision: LegalProvision
) -> None:
    db_session.add(Term(key="carriageway", provision_id=provision.id))
    db_session.flush()
    with pytest.raises(IntegrityError, match="fk_term_provision_id_legal_provision"):
        delete_row(db_session, "legal_provision", provision.id)


# --- sign_category and sign ----------------------------------------------------------------


@pytest.mark.parametrize("code", ["AB", "Ab", "Traffic-light", "1", "traffic_light"])
def test_category_code_format(db_session: Session, code: str) -> None:
    db_session.add(SignCategory(code=code, kind=SignKind.DANGER, position=1))
    assert_flush_fails(db_session, "ck_sign_category_code_format")


def test_category_accepts_letters_and_our_own_keys(db_session: Session) -> None:
    make_category(db_session, code="A", kind=SignKind.DANGER, position=1)
    make_category(db_session, code="traffic-light", kind=SignKind.TRAFFIC_LIGHT, position=2)


def test_category_kind_is_unique(db_session: Session) -> None:
    make_category(db_session, code="C", kind=SignKind.PROHIBITION, position=1)
    db_session.add(SignCategory(code="X", kind=SignKind.PROHIBITION, position=2))
    assert_flush_fails(db_session, "uq_sign_category_kind")


@pytest.fixture
def act(db_session: Session) -> LegalAct:
    return make_act(db_session)


@pytest.fixture
def category(db_session: Session) -> SignCategory:
    return make_category(db_session)


def test_sign_defaults(db_session: Session, act: LegalAct, category: SignCategory) -> None:
    sign = make_sign(db_session, act, category)
    db_session.refresh(sign)
    assert sign.regions == []
    assert sign.is_official_code is True
    assert sign.verified is False


def test_sign_code_is_unique_within_an_act_only(
    db_session: Session, act: LegalAct, category: SignCategory
) -> None:
    make_sign(db_session, act, category, code="F17", slug="f17", position=1)
    make_sign(db_session, make_act(db_session, key="kb-1975"), category, code="F17", slug="f17")
    db_session.add(
        Sign(act_id=act.id, category_id=category.id, code="F17", slug="f17-x", position=2)
    )
    assert_flush_fails(db_session, "uq_sign_act_id_code")


@pytest.mark.parametrize("code", ["C 43", "C43-", "-C43", "C43..1", "C43/1", ""])
def test_sign_code_format(
    db_session: Session, act: LegalAct, category: SignCategory, code: str
) -> None:
    db_session.add(Sign(act_id=act.id, category_id=category.id, code=code, slug="x", position=1))
    assert_flush_fails(db_session, "ck_sign_code_format")


@pytest.mark.parametrize(
    ("code", "slug"),
    [("Z1-C43", "z1-c43"), ("M33-P.2", "m33-p-2"), ("F34b.1", "f34b-1"), ("P.8", "p-8")],
)
def test_sign_accepts_composed_codes(
    db_session: Session, act: LegalAct, category: SignCategory, code: str, slug: str
) -> None:
    assert make_sign(db_session, act, category, code=code, slug=slug).id is not None


def test_sign_slug_must_be_kebab_case(
    db_session: Session, act: LegalAct, category: SignCategory
) -> None:
    db_session.add(Sign(act_id=act.id, category_id=category.id, code="C43", slug="C43", position=1))
    assert_flush_fails(db_session, "ck_sign_slug_kebab_case")


def test_sign_valid_period(db_session: Session, act: LegalAct, category: SignCategory) -> None:
    sign = make_sign(db_session, act, category)
    sign.valid_from = date(2027, 6, 1)
    sign.valid_until = date(2027, 1, 1)
    assert_flush_fails(db_session, "ck_sign_valid_period")


def test_category_with_signs_cannot_be_deleted(
    db_session: Session, act: LegalAct, category: SignCategory
) -> None:
    make_sign(db_session, act, category)
    with pytest.raises(IntegrityError, match="fk_sign_category_id_sign_category"):
        delete_row(db_session, "sign_category", category.id)


# --- sign_asset --------------------------------------------------------------------------------


@pytest.fixture
def sign(db_session: Session, act: LegalAct, category: SignCategory) -> Sign:
    return make_sign(db_session, act, category)


def test_asset_variant_is_unique_per_sign(db_session: Session, sign: Sign) -> None:
    make_asset(db_session, sign, variant="70")
    db_session.add(
        SignAsset(
            sign=sign,
            variant="70",
            file_path="signs/other.svg",
            media_type="image/svg+xml",
            source=AssetSource.OWN,
            license="CC0-1.0",
            sha256="0" * 64,
        )
    )
    assert_flush_fails(db_session, "uq_sign_asset_sign_id_variant")


@pytest.mark.parametrize(
    ("column", "value", "constraint"),
    [
        ("media_type", "image/gif", "ck_sign_asset_media_type_allowed"),
        ("sha256", "abc", "ck_sign_asset_sha256_format"),
        ("license", "", "ck_sign_asset_license_not_empty"),
        ("variant", "Default", "ck_sign_asset_variant_kebab_case"),
    ],
)
def test_asset_values_are_checked(
    db_session: Session, sign: Sign, column: str, value: str, constraint: str
) -> None:
    asset = make_asset(db_session, sign)
    setattr(asset, column, value)
    assert_flush_fails(db_session, constraint)


def test_external_image_needs_its_source_url(db_session: Session, sign: Sign) -> None:
    asset = make_asset(db_session, sign)
    asset.source = AssetSource.WIKIMEDIA_COMMONS
    assert_flush_fails(db_session, "ck_sign_asset_external_has_url")


# --- sign_relation and panel_use -----------------------------------------------------------


def test_relation_cannot_point_to_itself(db_session: Session, sign: Sign) -> None:
    db_session.add(
        SignRelation(sign_id=sign.id, related_sign_id=sign.id, kind=SignRelationKind.ENDS)
    )
    assert_flush_fails(db_session, "ck_sign_relation_not_to_itself")


def test_valid_until_only_on_equivalences(
    db_session: Session, act: LegalAct, category: SignCategory
) -> None:
    c43 = make_sign(db_session, act, category, code="C43", slug="c43", position=1)
    c45 = make_sign(db_session, act, category, code="C45", slug="c45", position=2)
    db_session.add(
        SignRelation(
            sign_id=c45.id,
            related_sign_id=c43.id,
            kind=SignRelationKind.ENDS,
            valid_until=date(2045, 1, 1),
        )
    )
    assert_flush_fails(db_session, "ck_sign_relation_valid_until_only_equivalence")


def test_two_signs_can_have_several_kinds_of_relation(
    db_session: Session, act: LegalAct, category: SignCategory
) -> None:
    c43 = make_sign(db_session, act, category, code="C43", slug="c43", position=1)
    c45 = make_sign(db_session, act, category, code="C45", slug="c45", position=2)
    db_session.add_all(
        [
            SignRelation(sign_id=c45.id, related_sign_id=c43.id, kind=SignRelationKind.ENDS),
            SignRelation(sign_id=c45.id, related_sign_id=c43.id, kind=SignRelationKind.SIMILAR_TO),
        ]
    )
    db_session.flush()


def test_panel_use_needs_exactly_one_target(db_session: Session, sign: Sign) -> None:
    db_session.add(PanelUse(panel_sign_id=sign.id, effect=PanelEffect.DISTANCE))
    assert_flush_fails(db_session, "ck_panel_use_one_target")


def test_panel_use_with_both_targets_is_rejected(
    db_session: Session, act: LegalAct, category: SignCategory
) -> None:
    panel = make_sign(db_session, act, category, code="M1", slug="m1", position=1)
    main = make_sign(db_session, act, category, code="C3", slug="c3", position=2)
    db_session.add(
        PanelUse(
            panel_sign_id=panel.id,
            main_sign_id=main.id,
            main_category_id=category.id,
            effect=PanelEffect.DISTANCE,
        )
    )
    assert_flush_fails(db_session, "ck_panel_use_one_target")


def test_panel_cannot_go_under_itself(db_session: Session, sign: Sign) -> None:
    db_session.add(PanelUse(panel_sign_id=sign.id, main_sign_id=sign.id, effect=PanelEffect.SCOPE))
    assert_flush_fails(db_session, "ck_panel_use_not_under_itself")


# --- links from lessons, questions and options ---------------------------------------------


def test_question_image_must_be_of_the_same_sign(
    db_session: Session, act: LegalAct, category: SignCategory
) -> None:
    c43 = make_sign(db_session, act, category, code="C43", slug="c43", position=1)
    c45 = make_sign(db_session, act, category, code="C45", slug="c45", position=2)
    c45_image = make_asset(db_session, c45)
    question = make_question(
        db_session,
        make_lesson(db_session, make_chapter(db_session)),
        make_law_reference(db_session),
    )
    db_session.add(
        QuestionSign(question_id=question.id, sign_id=c43.id, asset_id=c45_image.id, position=1)
    )
    assert_flush_fails(db_session, "fk_question_sign_sign_id_sign_asset")


def test_sign_shown_in_a_question_cannot_be_deleted(db_session: Session, sign: Sign) -> None:
    question = make_question(
        db_session,
        make_lesson(db_session, make_chapter(db_session)),
        make_law_reference(db_session),
    )
    db_session.add(QuestionSign(question_id=question.id, sign_id=sign.id, position=1))
    db_session.flush()
    with pytest.raises(IntegrityError, match="fk_question_sign_sign_id_sign"):
        delete_row(db_session, "sign", sign.id)


def test_sign_taught_by_a_lesson_cannot_be_deleted(db_session: Session, sign: Sign) -> None:
    lesson = make_lesson(db_session, make_chapter(db_session))
    link = LessonSign(lesson_id=lesson.id, sign_id=sign.id, position=1)
    db_session.add(link)
    db_session.flush()
    db_session.refresh(link)
    assert link.role is LessonSignRole.TEACHES
    with pytest.raises(IntegrityError, match="fk_lesson_sign_sign_id_sign"):
        delete_row(db_session, "sign", sign.id)


def test_image_used_as_an_answer_cannot_be_deleted(db_session: Session, sign: Sign) -> None:
    question = make_question(
        db_session,
        make_lesson(db_session, make_chapter(db_session)),
        make_law_reference(db_session),
    )
    option: Option = make_option(db_session, question, key="a", position=1, is_correct=True)
    image = make_asset(db_session, sign)
    option.sign_asset_id = image.id
    db_session.flush()
    with pytest.raises(IntegrityError, match="fk_option_sign_asset_id_sign_asset"):
        delete_row(db_session, "sign_asset", image.id)


def test_provision_cited_by_a_question_cannot_be_deleted(
    db_session: Session, provision: LegalProvision
) -> None:
    question = make_question(
        db_session,
        make_lesson(db_session, make_chapter(db_session)),
        make_law_reference(db_session),
    )
    question.provision_id = provision.id
    db_session.flush()
    with pytest.raises(IntegrityError, match="fk_question_provision_id_legal_provision"):
        delete_row(db_session, "legal_provision", provision.id)


def test_provision_cited_by_a_lesson_cannot_be_deleted(
    db_session: Session, provision: LegalProvision
) -> None:
    lesson = make_lesson(db_session, make_chapter(db_session))
    db_session.add(LessonProvision(lesson_id=lesson.id, provision_id=provision.id, position=1))
    db_session.flush()
    with pytest.raises(IntegrityError, match="fk_lesson_provision_provision_id_legal_provision"):
        delete_row(db_session, "legal_provision", provision.id)
