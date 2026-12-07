"""Named cache actions require a real COST symbol, even without any NPCs."""
import unittest

from adventure_studio.scumm_bootstrap import inject_actor_bindings


class V6CostumeResourceSymbolsTest(unittest.TestCase):
    def test_resource_only_costume_has_declaration_and_definition_without_actors(self):
        source = 'room ResRoom {\n    cost egoCost = "devil.cost";\n}\n'
        header = "room ResRoom {\n}\n"
        emitted, symbols = inject_actor_bindings(
            source, header, (), (), ("Harbor",), runtime_costumes={"ReserveCoat"},
        )
        self.assertIn('    cost ReserveCoatCost = "ReserveCoat.cost";\n', emitted)
        self.assertIn("    cost ReserveCoatCost;\n", symbols)
        self.assertNotIn("setActorCostume", emitted)
        self.assertEqual(inject_actor_bindings(source, header, (), (), ("Harbor",)), (source, header))
