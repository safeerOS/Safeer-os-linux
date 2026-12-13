"""Suricode 13. 12. 2026: nastavitve CI (checkout brez shranjenih poverilnic, cooldown, predpomnilnik PR)."""
import pathlib
import unittest

import yaml

KOREN = pathlib.Path(__file__).resolve().parent.parent
DELOVNI = sorted((KOREN / ".github" / "workflows").glob("*.yml"))


class _BrezPodvojenih(yaml.SafeLoader):
    pass


def _mapiranje(nalagalnik, vozlisce, deep=False):
    kljuci = [nalagalnik.construct_object(k, deep=True) for k, _ in vozlisce.value]
    if len(kljuci) != len(set(kljuci)):
        raise ValueError(f"podvojen kljuc YAML: {kljuci}")
    return yaml.SafeLoader.construct_mapping(nalagalnik, vozlisce, deep)


_BrezPodvojenih.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapiranje)


class CiVarnost(unittest.TestCase):
    def test_vsak_checkout_brez_shranjenih_poverilnic(self):
        n = 0
        for f in DELOVNI:
            for ime, posel in yaml.safe_load(f.read_text())["jobs"].items():
                for k in posel.get("steps", []):
                    if str(k.get("uses", "")).startswith("actions/checkout@"):
                        n += 1
                        self.assertIs((k.get("with") or {}).get("persist-credentials"), False, f"{f.name}:{ime}")
        self.assertGreater(n, 0)

    def test_dependabot_ima_zamik(self):
        d = yaml.load((KOREN / ".github" / "dependabot.yml").read_text(), Loader=_BrezPodvojenih)
        for u in d["updates"]:
            self.assertEqual(u["cooldown"]["default-days"], 7, u["package-ecosystem"])

    def test_pull_request_ne_zapisuje_predpomnilnika(self):
        for f in DELOVNI:
            for ime, posel in yaml.safe_load(f.read_text())["jobs"].items():
                for k in posel.get("steps", []):
                    if str(k.get("uses", "")).startswith("actions/cache/save@"):
                        self.assertIn("github.event_name != 'pull_request'", str(k.get("if", "")), f"{f.name}:{ime}")


if __name__ == "__main__":
    unittest.main()
