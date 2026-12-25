import tempfile,unittest,struct,zipfile
from pathlib import Path
import preflight,api_inventory

class TestTools(unittest.TestCase):
 def test_actual_prebuilts(self):
  files=list((preflight.APP/"app/src/main/jniLibs/armeabi").glob("*.so"))
  self.assertEqual(len(files),3)
  results=[preflight.native_record(f) for f in files]
  self.assertEqual(sum(x["root_component"] for x in results),1)
  for x in results:
   self.assertFalse(x["runtime_verified"])
   self.assertEqual(len(x["sha256"]),64)
 def test_wrong_arch(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"bad.so";p.write_bytes(b"not elf")
   with self.assertRaises(ValueError):preflight.native_record(p)
   h=bytearray(52);h[:7]=b"\x7fELF\x01\x01\x01";struct.pack_into("<HHI",h,16,3,62,1);struct.pack_into("<I",h,36,5<<24);p.write_bytes(h)
   with self.assertRaises(ValueError):preflight.native_record(p)
 def test_missing_sdk_fails_closed(self):
  with tempfile.TemporaryDirectory() as d:
   r=preflight.inventory(d,d,d)
   self.assertFalse(r["build_attempt_permitted"]);self.assertFalse(r["install_permitted"])
   self.assertFalse(r["checks"]["sdk_platform_35"]);self.assertFalse(r["checks"]["full_jdk"])
   self.assertTrue(r["checks"]["mac_unchanged"])
 def test_bundled_stub_descriptors(self):
  r=api_inventory.audit(api_inventory.STUB)
  self.assertEqual(len(r["checks"]),14)
  self.assertTrue(all(x["declared_in"] for x in r["checks"]))
  self.assertFalse(r["runtime_verified"])
  self.assertTrue(any(x["declared_in"]!=x["owner"] for x in r["checks"]))
 def test_no_classes_are_missing_declarations(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"empty.jar"
   with zipfile.ZipFile(p,"w"):pass
   r=api_inventory.audit(p)
   self.assertTrue(all(x["declared_in"] is None for x in r["checks"]))
 def test_truncated_class(self):
  with self.assertRaises(ValueError):api_inventory.members(b"\xca\xfe\xba\xbe")
if __name__=="__main__":unittest.main(verbosity=2)
