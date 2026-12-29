from quality_audit import audit


def test_detail_motion_and_flat():
    for row in audit():
        ref, inv = row["single"], row["inverse"]
        if row["scene"] == "edge":
            assert inv["mtf50"] >= .95*ref["mtf50"]
            assert inv["mtf10"] >= .95*ref["mtf10"]
        elif row["scene"] == "motion":
            assert inv["changed_core_fraction"] == 0
        elif row["scene"] == "texture":
            assert inv["false_chroma_dn"] <= ref["false_chroma_dn"]
            assert inv["contrast_transfer"] >= .95*ref["contrast_transfer"]
        elif row["scene"] == "flat":
            assert inv["rms_dn"] < ref["rms_dn"]
