"""Count actual distinct generated v6 stores, including legacy engine strings."""
from types import SimpleNamespace
import unittest

from adventure_studio.scumm_array_capacity import array_link_options, array_store_symbols
from adventure_studio.scumm_live_caption import ApplyCaptionValueStep, SetCaptionValueStep
from adventure_studio.scumm_room_notice import RoomNoticeStep


class NativeArrayCapacityTest(unittest.TestCase):
    def test_existing_small_projects_keep_linker_default(self):
        self.assertEqual(array_link_options('VAR_GUI_MSG[0] = "Boot";\ndimInt(invObj,8);', ()), [])

    def test_count_allocation_not_reference_or_repeated_dimension(self):
        legacy = "\n".join(f'VAR_Menu{i}[0] = "Text";' for i in range(22))
        lists = "\n".join(f"dimInt(ASStateList_L{i},0);" for i in range(52))
        grids = "\n".join(f"dimInt2(ASStateGrid_G{i},0,0);" for i in range(50))
        compiled = "\n".join((legacy, lists, grids, "dimInt(invObj,8);", "dimInt(actorObject,16);",
                              "dimInt(dialogList,20);", "dimInt(dialogList,20);",
                              "//dimInt(Unused,20);"))
        steps = SimpleNamespace(steps=(SetCaptionValueStep("test", "1"), SetCaptionValueStep("test", "2"),
                                       ApplyCaptionValueStep("Open", "never_written_without_fabrication"),
                                       RoomNoticeStep("?", presentation="modal")))
        stores = array_store_symbols(compiled, (steps,))
        self.assertEqual(len(stores), 128 + 2)
        self.assertIn("ASCaption_test", stores)
        self.assertIn("VAR_GUI_COLORS", stores)
        self.assertNotIn("Unused", stores)
        self.assertEqual(array_link_options(compiled, (steps,)), ["-max-array", "131"])

    def test_sentinel_is_reserved_even_at_the_old_boundary(self):
        bootstrap = "\n".join(f"dimInt(ASStateList_L{i},0);" for i in range(99))
        self.assertEqual(array_link_options(bootstrap, ()), ["-max-array", "101"])
