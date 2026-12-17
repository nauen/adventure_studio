"""The v6 Studio crosswalk cannot hide upstream entries or invent evidence."""
import json
import unittest

from scripts.render_scummc_studio_crosswalk import AUTHOR_TASKS, REFERENCE, baseline_status, markdown_text, render, rows


class ScummCStudioCrosswalkTests(unittest.TestCase):
    def setUp(self):
        self.inventory = json.loads((REFERENCE / "scummc-surface.json").read_text(encoding="utf-8"))
        self.evidence = json.loads((REFERENCE / "scummc-studio-evidence.json").read_text(encoding="utf-8"))

    def test_every_v6_builtin_and_tool_is_included_and_v7_is_not(self):
        table = self.inventory["builtin_tables"]
        expected = {item["name"] for key in ("scc_func_v6_v7", "scc_func_v6_only") for item in table[key]}
        actual = {row["ScummC-Name"] for row in rows(self.inventory, self.evidence) if row["Art"] == "Compiler-Builtin"}
        self.assertEqual(expected, actual)
        self.assertNotIn("smushPlay", actual)
        self.assertEqual(len(expected), 325)
        self.assertEqual(sum(row["Art"] == "Werkzeug" for row in rows(self.inventory, self.evidence)), 15)

    def test_variants_are_not_silently_removed(self):
        table = self.inventory["builtin_tables"]
        index = {row["ID"]: row for row in rows(self.inventory, self.evidence)}
        expected = sum(item["name"] == "enqueueObject" for key in ("scc_func_v6_v7", "scc_func_v6_only")
                       for item in table[key])
        self.assertEqual(len(index["builtin:enqueueObject"]["Tabellenvarianten"].split(" / ")), expected)

    def test_unjustified_full_acceptance_is_rejected(self):
        entry = self.evidence["eintraege"]["builtin:fadeOut"]
        entry.update(status="Abgenommen", studio="Editor", export="V6", offen="", belege=[])
        with self.assertRaisesRegex(ValueError, "Nachweis erforderlich"):
            rows(self.inventory, self.evidence)
        entry.update(belege=["https://example.test/fixture"], offen="Nicht geprüft")
        with self.assertRaisesRegex(ValueError, "Restlücke"):
            rows(self.inventory, self.evidence)

    def test_out_of_target_commands_remain_visible_without_counting_as_accepted(self):
        entry = self.evidence["eintraege"]["builtin:fadeOut"]
        entry.update(status="Nicht im v6-Ziel", studio="", export="Nur im anderen Zielinterpreter.",
                     offen="", belege=[])
        with self.assertRaisesRegex(ValueError, "Belegte Zielgrenze erforderlich"):
            rows(self.inventory, self.evidence)
        entry["belege"] = ["https://example.test/fixture"]
        data = rows(self.inventory, self.evidence)
        row = next(item for item in data if item["ID"] == "builtin:fadeOut")
        self.assertEqual(row["Stand"], "Nicht im v6-Ziel")
        self.assertIn("| Nicht im Ziel | Nicht im Ziel |", markdown_text(data))
        entry["studio"] = "Falscher Nachweis"
        with self.assertRaisesRegex(ValueError, "keinen Studio-Nachweis"):
            rows(self.inventory, self.evidence)

    def test_wrong_source_revision_is_rejected(self):
        self.evidence["upstream_commit"] = "different"
        with self.assertRaisesRegex(ValueError, "Quellrevision"):
            rows(self.inventory, self.evidence)

    def test_readable_view_groups_every_mapped_row_once_by_authors_task(self):
        markdown = render()["SCUMMC_ABGLEICH.md"]
        rooms = markdown.index("### V6-04 Räume, Grafik und Laufwege")
        sound = markdown.index("### V6-06 Ton und Musik")
        tools = markdown.index("### V6-07 Import, Werkzeuge, Export und Diagnose")
        self.assertIn("| [setRoomColor]", markdown[rooms:sound])
        self.assertIn("| [startSound]", markdown[sound:tools])
        self.assertIn("| [sld]", markdown[tools:])
        for row in rows(self.inventory, self.evidence):
            count = markdown.count(f'[{row["ScummC-Name"]}]({row["Quelle"]})')
            self.assertEqual(count, int(row["Art"] != "Grammatik-Index"))

    def test_identical_studio_paths_and_proofs_share_a_row_only_in_the_readable_view(self):
        data = rows(self.inventory, self.evidence)
        grouped = [line for line in markdown_text(data).splitlines()
                   if line.startswith("| ") and "[dbgPrintAt]" in line]
        self.assertEqual(len(grouped), 1)
        self.assertIn("[dbgPrintMumble]", grouped[0])
        self.assertNotIn("[sysPrintAt]", grouped[0])
        self.assertEqual(sum(r["ID"] in ("builtin:dbgPrintAt", "builtin:dbgPrintMumble")
                             for r in data), 2)

    def test_room_resource_rows_link_to_pinned_rules_without_counting_them_as_builtins(self):
        data = rows(self.inventory, self.evidence)
        resources = {row["ID"]: row for row in data if row["Art"] == "Ressource"}
        self.assertIn("resource:room-boxm", resources)
        self.assertEqual(resources["resource:room-trans"]["Stand"],
                         self.evidence["ressourcen"]["room-trans"]["status"])
        self.assertIn("roomdecl", resources["resource:room-image"]["Tabellenvarianten"])
        self.assertEqual(sum(row["Art"] == "Compiler-Builtin" for row in data), 325)
        self.evidence["ressourcen"]["room-image"]["regeln"] = ["not_pinned"]
        with self.assertRaisesRegex(ValueError, "Grammatikregel"):
            rows(self.inventory, self.evidence)

    def test_every_function_has_one_of_the_seven_filterable_fields(self):
        data = rows(self.inventory, self.evidence)
        functions = [row for row in data if row["Art"] != "Grammatik-Index"]
        self.assertEqual(len(functions), 387)
        self.assertEqual({row["2-V6-Prüffeld"] for row in functions}, set(AUTHOR_TASKS))
        by_id = {row["ID"]: row["2-V6-Prüffeld"] for row in data}
        self.assertEqual(by_id["builtin:setVerbXY"], AUTHOR_TASKS[0])
        self.assertEqual(by_id["builtin:dbgPrintAt"], AUTHOR_TASKS[6])
        self.assertEqual(by_id["builtin:imPlayerSetDetune"], AUTHOR_TASKS[5])

    def test_baseline_states_are_separate_from_open_variants(self):
        self.assertEqual(baseline_status("Compiler-Builtin", "Teilbelegt", {"offen": "Ungeprüfte Variante"}), ("Ja", "Ja"))
        self.assertEqual(baseline_status("Compiler-Builtin", "Prüfbedarf", {}), ("Unklar", "Nicht belegt"))
        self.assertEqual(baseline_status("Compiler-Builtin", "Prüfbedarf", {"implementiert": "Ja"}), ("Ja", "Nicht belegt"))
        self.assertEqual(baseline_status("Grammatik-Index", "Quellenindex", {}), ("—", "—"))

    def test_views_are_current(self):
        for name, content in render().items():
            self.assertEqual((REFERENCE / name).read_bytes(), content.encode("utf-8"))
