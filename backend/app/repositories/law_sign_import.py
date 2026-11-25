"""Write the law outline and the sign catalogue (ADR-004) with the importer's rules
(ADR-002):

- rows are matched by key or code, so ids stay stable across imports;
- only values that differ are written, so a second run changes nothing;
- acts, provisions, sign categories and signs are never deleted: ``removed()`` lists
  any that content/ lost, and the import is refused before anything is written;
- translations and link rows (provision links, relations, panel uses) follow the files.

The caller owns the transaction: on any exception, roll back.
"""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import select

from app.importer.law_schemas import SignCategoryEntry
from app.importer.reader import (
    ActContent,
    ContentTree,
    ImageContent,
    ProvisionContent,
    SignContent,
)
from app.importer.validate import OFFICIAL_CATEGORY
from app.models import (
    LegalAct,
    LegalActTranslation,
    LegalProvision,
    LegalProvisionText,
    PanelUse,
    Sign,
    SignAsset,
    SignCategory,
    SignCategoryTranslation,
    SignProvision,
    SignProvisionRole,
    SignRelation,
    SignRelationKind,
    SignTranslation,
)
from app.repositories.import_base import RowWriter

Links = dict[int, dict[tuple[Any, ...], Any]]


class LawAndSignImport(RowWriter):
    def removed(self, tree: ContentTree) -> list[str]:
        """What the database holds and content/ no longer has (never deleted, ADR-002)."""
        acts = {act.key for act in tree.acts}
        provisions = {(act.key, p.key) for act in tree.acts for p in act.provisions}
        categories = {category.code for category in tree.sign_categories}
        signs = {(sign.act_key, sign.entry.code) for sign in tree.signs}

        removed = [
            f"act {key}" for key in self.session.scalars(select(LegalAct.key)) if key not in acts
        ]
        provision_rows = self.session.execute(
            select(LegalAct.key, LegalProvision.key).join(
                LegalProvision, LegalProvision.act_id == LegalAct.id
            )
        )
        removed += [
            f"provision {act}/{key}" for act, key in provision_rows if (act, key) not in provisions
        ]
        removed += [
            f"sign category {code}"
            for code in self.session.scalars(select(SignCategory.code))
            if code not in categories
        ]
        sign_rows = self.session.execute(
            select(LegalAct.key, Sign.code).join(Sign, Sign.act_id == LegalAct.id)
        )
        removed += [f"sign {act}/{code}" for act, code in sign_rows if (act, code) not in signs]
        return removed

    def sync(self, tree: ContentTree) -> dict[str, LegalProvision]:
        """Returns every provision by "<act key>:<provision key>", for lessons and questions."""
        acts = self._sync_acts(tree.acts)
        provisions = {
            content.key: self._sync_provisions(acts[content.key], content.provisions)
            for content in tree.acts
        }
        categories = self._sync_categories(tree.sign_categories)
        signs = self._sync_signs(tree.signs, acts, categories)
        self._sync_sign_links(tree.signs, signs, provisions, categories)
        return {
            f"{act_key}:{key}": provision
            for act_key, act_provisions in provisions.items()
            for key, provision in act_provisions.items()
        }

    # --- acts and their outline -------------------------------------------------------

    def _sync_acts(self, contents: Sequence[ActContent]) -> dict[str, LegalAct]:
        existing = {act.key: act for act in self.session.scalars(select(LegalAct))}
        created: set[str] = set()
        for content in contents:
            file = content.act
            values = {
                "region": file.region,
                "signed_on": file.signed_on,
                "numac": file.numac,
                "published_on": file.published_on,
                "in_force_from": file.in_force_from,
                "in_force_until": file.in_force_until,
                "verified": file.verified,
            }
            act = existing.get(content.key)
            if act is None:
                act = self._create(LegalAct(key=content.key, **values), "acts")
                existing[content.key] = act
                created.add(content.key)
            else:
                self._assign(act, values, "acts")
            texts = {
                lang: {
                    "title": title,
                    "official_url": file.official_url.get(lang),
                    "structure_url": file.structure_url.get(lang),
                }
                for lang, title in file.title.items()
            }
            self._sync_translations(
                act.translations, texts, LegalActTranslation, {"act": act}, "act translations"
            )
        # Second pass: an act may be replaced by one that is listed after it.
        for content in contents:
            target = content.act.replaced_by
            kind = None if content.key in created else "acts"
            replacement = {"replaced_by_id": existing[target].id if target else None}
            self._assign(existing[content.key], replacement, kind)
        return existing

    def _sync_provisions(
        self, act: LegalAct, contents: Sequence[ProvisionContent]
    ) -> dict[str, LegalProvision]:
        existing = {
            provision.key: provision
            for provision in self.session.scalars(
                select(LegalProvision).where(LegalProvision.act_id == act.id)
            )
        }
        self._park([(existing[c.key], c.position) for c in contents if c.key in existing])
        for content in contents:  # document order: a parent always comes before its children
            values = {
                "parent_id": existing[content.parent_key].id if content.parent_key else None,
                "kind": content.kind,
                "number": content.number,
                "position": content.position,
                "verified": content.verified,
            }
            provision = existing.get(content.key)
            if provision is None:
                provision = LegalProvision(act_id=act.id, key=content.key, **values)
                existing[content.key] = self._create(provision, "provisions")
            else:
                self._assign(provision, values, "provisions")
            self._sync_translations(
                provision.texts,
                {lang: {"heading": heading} for lang, heading in content.heading.items()},
                LegalProvisionText,
                {"provision": provision},
                "provision headings",
            )
        return existing

    # --- sign catalogue ---------------------------------------------------------------

    def _sync_categories(self, contents: Sequence[SignCategoryEntry]) -> dict[str, SignCategory]:
        existing = {
            category.code: category for category in self.session.scalars(select(SignCategory))
        }
        positions = {entry.code: position for position, entry in enumerate(contents, start=1)}
        self._park([(existing[code], p) for code, p in positions.items() if code in existing])
        for entry in contents:
            values = {"kind": entry.kind, "position": positions[entry.code]}
            category = existing.get(entry.code)
            if category is None:
                category = SignCategory(code=entry.code, **values)
                existing[entry.code] = self._create(category, "sign categories")
            else:
                self._assign(category, values, "sign categories")
            texts = {
                lang: {"name": name, "description": entry.description.get(lang)}
                for lang, name in entry.name.items()
            }
            self._sync_translations(
                category.translations,
                texts,
                SignCategoryTranslation,
                {"category": category},
                "sign category translations",
            )
        return existing

    def _sync_signs(
        self,
        contents: Sequence[SignContent],
        acts: Mapping[str, LegalAct],
        categories: Mapping[str, SignCategory],
    ) -> dict[tuple[str, str], Sign]:
        existing = {(sign.act_id, sign.code): sign for sign in self.session.scalars(select(Sign))}
        wanted = [(content, (acts[content.act_key].id, content.entry.code)) for content in contents]
        self._park([(existing[key], c.position) for c, key in wanted if key in existing])

        signs: dict[tuple[str, str], Sign] = {}
        for content, key in wanted:
            entry = content.entry
            values = {
                "category_id": categories[content.category_code].id,
                "slug": content.slug,
                "family": entry.family,
                "shape": entry.shape,
                "value_kind": entry.value_kind,
                "is_official_code": OFFICIAL_CATEGORY.match(content.category_code) is not None,
                "position": content.position,
                "regions": entry.regions,
                "valid_from": entry.valid_from,
                "valid_until": entry.valid_until,
                "verified": entry.verified,
            }
            sign = existing.get(key)
            if sign is None:
                sign = self._create(Sign(act_id=key[0], code=entry.code, **values), "signs")
            else:
                self._assign(sign, values, "signs")
            texts = {
                lang: {"name": name, "meaning_md": entry.meaning.get(lang)}
                for lang, name in entry.name.items()
            }
            self._sync_translations(
                sign.translations, texts, SignTranslation, {"sign": sign}, "sign translations"
            )
            self._sync_images(sign, content.images)
            signs[(content.act_key, entry.code)] = sign
        return signs

    def _sync_images(self, sign: Sign, images: Sequence[ImageContent]) -> None:
        """Images follow the files, keyed by variant. A deleted image that a question
        still shows is refused by the database (RESTRICT)."""
        existing = {asset.variant: asset for asset in sign.assets}
        for image in images:
            entry = image.entry
            values = {
                "value": entry.value,
                "file_path": image.file_path,
                "media_type": image.media_type,
                "source": entry.source,
                "source_url": entry.source_url,
                "author": entry.author,
                "license": entry.license,
                "license_url": entry.license_url,
                "sha256": image.sha256,
            }
            asset = existing.get(entry.variant)
            if asset is None:
                asset = SignAsset(sign=sign, variant=entry.variant, data=image.data, **values)
                self._create(asset, "sign images")
            elif asset.sha256 != image.sha256:
                self._assign(asset, {**values, "data": image.data}, "sign images")
            else:
                self._assign(asset, values, "sign images")
        wanted = {image.entry.variant for image in images}
        for variant, asset in existing.items():
            if variant not in wanted:
                sign.assets.remove(asset)
                self.report.deleted["sign images"] += 1

    def _sync_sign_links(
        self,
        contents: Sequence[SignContent],
        signs: Mapping[tuple[str, str], Sign],
        provisions: Mapping[str, Mapping[str, LegalProvision]],
        categories: Mapping[str, SignCategory],
    ) -> None:
        ids = [sign.id for sign in signs.values()]
        current_provisions: Links = defaultdict(dict)
        for link in self.session.scalars(
            select(SignProvision).where(SignProvision.sign_id.in_(ids))
        ):
            current_provisions[link.sign_id][(link.provision_id, link.role)] = link
        current_relations: Links = defaultdict(dict)
        for relation in self.session.scalars(
            select(SignRelation).where(SignRelation.sign_id.in_(ids))
        ):
            current_relations[relation.sign_id][(relation.related_sign_id, relation.kind)] = (
                relation
            )
        current_panels: Links = defaultdict(dict)
        for use in self.session.scalars(select(PanelUse).where(PanelUse.panel_sign_id.in_(ids))):
            target = (use.main_sign_id, use.main_category_id, use.effect)
            current_panels[use.panel_sign_id][target] = use

        by_act: dict[str, dict[str, Sign]] = defaultdict(dict)
        for (act_key, code), row in signs.items():
            by_act[act_key][code] = row

        for content in contents:
            entry = content.entry
            sign = signs[(content.act_key, entry.code)]
            act_provisions = provisions[content.act_key]
            act_signs = by_act[content.act_key]

            defined = [entry.defined_in] if entry.defined_in else []
            wanted_links = [
                (act_provisions[key].id, role)
                for role, keys in (
                    (SignProvisionRole.DEFINES, defined),
                    (SignProvisionRole.CITED, entry.cited_in),
                    (SignProvisionRole.TRANSITIONAL, entry.transitional_in),
                )
                for key in keys
            ]
            self._sync_links(
                current_provisions[sign.id],
                wanted_links,
                SignProvision,
                ("provision_id", "role"),
                {"sign_id": sign.id},
                "sign provision links",
            )

            wanted_relations = [
                (act_signs[code].id, kind)
                for kind, codes in (
                    (SignRelationKind.ENDS, entry.ends),
                    (SignRelationKind.COMPOSED_OF, entry.composed_of),
                    (SignRelationKind.SIMILAR_TO, entry.similar_to),
                )
                for code in codes
            ]
            self._sync_links(
                current_relations[sign.id],
                wanted_relations,
                SignRelation,
                ("related_sign_id", "kind"),
                {"sign_id": sign.id},
                "sign relations",
            )

            wanted_panels = [
                (
                    act_signs[target.sign].id if target.sign else None,
                    categories[target.category].id if target.category else None,
                    target.effect,
                )
                for target in entry.panel_for
            ]
            self._sync_links(
                current_panels[sign.id],
                wanted_panels,
                PanelUse,
                ("main_sign_id", "main_category_id", "effect"),
                {"panel_sign_id": sign.id},
                "panel uses",
            )
