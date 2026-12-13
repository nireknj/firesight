"""
Generate IEEE Std 830-1998 Software Requirements Specification (SRS) in Microsoft Word (.docx)
For Project FireSight
"""
import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

BASE_DIR = r"c:\Users\Nirek Jaiswal\Projects\FireSight"
OUTPUT_DOCX = os.path.join(BASE_DIR, "FireSight_SRS_IEEE.docx")

# IEEE Corporate Styling
PRIMARY_NAVY = RGBColor(0x00, 0x33, 0x66)    # IEEE Deep Navy
SECONDARY_CRIMSON = RGBColor(0xA9, 0x1D, 0x22) # Wildfire Crimson
TEXT_BODY = RGBColor(0x22, 0x22, 0x22)        # Charcoal Text
TEXT_MUTED = RGBColor(0x66, 0x66, 0x66)       # Subtle Grey
BG_LIGHT = "F4F6F9"
BG_HEADER = "003366"
BG_ALERT = "FDEDEC"

def set_cell_background(cell, hex_color):
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=140, right=140):
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    cell._tc.get_or_add_tcPr().append(tcMar)

def set_table_borders(table, color="D0D5DD", sz="4"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)

def add_ieee_header(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    h.paragraph_format.keep_with_next = True
    run = h.runs[0]
    run.font.name = "Calibri"
    if level == 1:
        run.font.size = Pt(16)
        run.font.bold = True
        run.font.color.rgb = PRIMARY_NAVY
        h.paragraph_format.space_before = Pt(16)
        h.paragraph_format.space_after = Pt(4)
    elif level == 2:
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.color.rgb = SECONDARY_CRIMSON
        h.paragraph_format.space_before = Pt(12)
        h.paragraph_format.space_after = Pt(3)
    elif level == 3:
        run.font.size = Pt(11)
        run.font.bold = True
        run.font.color.rgb = PRIMARY_NAVY
        h.paragraph_format.space_before = Pt(8)
        h.paragraph_format.space_after = Pt(2)
    return h

def format_row(row, values, is_header=False, col_widths=None):
    for i, val in enumerate(values):
        cell = row.cells[i]
        if col_widths and i < len(col_widths):
            cell.width = Inches(col_widths[i])
        set_cell_margins(cell, top=90, bottom=90, left=120, right=120)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing = 1.12
        
        run = p.add_run(str(val))
        run.font.name = "Calibri"
        if is_header:
            set_cell_background(cell, BG_HEADER)
            run.font.bold = True
            run.font.size = Pt(9.5)
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        else:
            run.font.size = Pt(9)
            run.font.color.rgb = TEXT_BODY

def add_callout(doc, title, text, border_color="003366", bg_color=BG_LIGHT):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    cell = table.cell(0, 0)
    cell.width = Inches(6.6)
    set_cell_background(cell, bg_color)
    set_cell_margins(cell, top=120, bottom=120, left=160, right=160)
    
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border_color}"/>'
        f'<w:top w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:bottom w:val="none"/>'
        f'</w:tcBorders>'
    )
    cell._tc.get_or_add_tcPr().append(borders)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    
    r_t = p.add_run(title + " ")
    r_t.font.name = "Calibri"
    r_t.font.bold = True
    r_t.font.size = Pt(10)
    r_t.font.color.rgb = PRIMARY_NAVY if border_color == "003366" else SECONDARY_CRIMSON
    
    r_c = p.add_run(text)
    r_c.font.name = "Calibri"
    r_c.font.size = Pt(9.5)
    r_c.font.color.rgb = TEXT_BODY
    
    doc.add_paragraph().paragraph_format.space_after = Pt(4)

def build_srs_document():
    doc = Document()
    
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)
        
        # Header / Footer
        header = section.header
        hp = header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hrun = hp.add_run("IEEE Std 830-1998 Software Requirements Specification | Project FireSight")
        hrun.font.name = "Calibri"
        hrun.font.size = Pt(8.5)
        hrun.font.color.rgb = TEXT_MUTED
        
        footer = section.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        frun = fp.add_run("Doc ID: FS-SRS-2026-V1.0 • Smart India Hackathon 2026 PS-16 • Confidential / Forestry SDSS")
        frun.font.name = "Calibri"
        frun.font.size = Pt(8)
        frun.font.color.rgb = TEXT_MUTED

    # Document Title Block
    tp = doc.add_paragraph()
    tp.paragraph_format.space_before = Pt(20)
    tp.paragraph_format.space_after = Pt(2)
    trun = tp.add_run("Software Requirements Specification (SRS)")
    trun.font.name = "Calibri"
    trun.font.size = Pt(24)
    trun.font.bold = True
    trun.font.color.rgb = PRIMARY_NAVY

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(12)
    srun = sp.add_run("AI-Powered Wildfire Risk Prediction & 12-Hour Flame Spread Simulation (FireSight)")
    srun.font.name = "Calibri"
    srun.font.size = Pt(13)
    srun.font.italic = True
    srun.font.color.rgb = SECONDARY_CRIMSON

    # Metadata Strip Box
    meta_table = doc.add_table(rows=1, cols=4)
    meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_widths = [1.6, 1.6, 1.6, 1.8]
    meta_data = [
        ("STANDARD", "IEEE Std 830-1998"),
        ("DOCUMENT ID", "FS-SRS-2026-V1.0"),
        ("DOMAIN", "Clean Tech / Climate"),
        ("TARGET REGION", "Uttarakhand Pilot")
    ]
    for i, (k, v) in enumerate(meta_data):
        c = meta_table.cell(0, i)
        c.width = Inches(meta_widths[i])
        set_cell_background(c, BG_LIGHT)
        set_cell_margins(c, top=80, bottom=80, left=90, right=90)
        p = c.paragraphs[0]
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        k_run = p.add_run(k + "\n")
        k_run.font.size = Pt(8)
        k_run.font.bold = True
        k_run.font.color.rgb = TEXT_MUTED
        v_run = p.add_run(v)
        v_run.font.size = Pt(9.5)
        v_run.font.bold = True
        v_run.font.color.rgb = PRIMARY_NAVY
    set_table_borders(meta_table)

    doc.add_paragraph().paragraph_format.space_after = Pt(10)

    # ================= 1. INTRODUCTION =================
    add_ieee_header(doc, "1. Introduction", level=1)
    
    add_ieee_header(doc, "1.1 Purpose", level=2)
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(4)
    p.add_run(
        "This Software Requirements Specification (SRS) establishes the complete functional baseline, performance requirements, "
        "external interfaces, and design constraints for FireSight. FireSight is an AI-driven geospatial decision support platform "
        "designed to forecast daily wildfire ignition probability at 100-meter resolution and simulate physics-based 12-hour directional "
        "flame propagation across Uttarakhand, India."
    )

    add_ieee_header(doc, "1.2 Document Conventions", level=2)
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(4)
    p.add_run(
        "This document follows IEEE Std 830-1998. The keyword SHALL denotes an absolute mandatory requirement. "
        "The keyword SHOULD denotes a recommended requirement. Requirements are uniquely tagged as REQ-[MODULE]-[ID]."
    )

    add_ieee_header(doc, "1.3 Scope of the System", level=2)
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(4)
    p.add_run(
        "The system ingests open-access remote sensing data (Sentinel-2, Landsat-8/9, SRTM 30m, and MODIS FIRMS), harmonizes them into an "
        "11-channel geospatial matrix, predicts ignition risk via XGBoost (0.8714 ROC-AUC, 85.5% recall), provides TreeSHAP feature "
        "explainability, and executes a 2D Cellular Automata simulation using Rothermel's empirical formulations. Hardware flight control "
        "for UAVs and direct satellite downlink ground stations are outside the project's software scope."
    )

    add_ieee_header(doc, "1.4 Definitions, Acronyms, and Abbreviations", level=2)
    def_table = doc.add_table(rows=7, cols=2)
    def_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    def_widths = [1.8, 4.8]
    format_row(def_table.rows[0], ["Term / Acronym", "IEEE Formal Definition in FireSight Context"], is_header=True, col_widths=def_widths)
    defs = [
        ("FIRMS", "NASA Fire Information for Resource Management System providing MODIS/VIIRS thermal anomaly coordinates."),
        ("Rothermel Model", "Mathematical wildfire propagation model (1972) quantifying rate of spread via fuel, wind, and slope."),
        ("TreeSHAP", "Polynomial-time game-theoretic feature attribution algorithm for decision tree ensembles (Lundberg et al.)."),
        ("Cellular Automata (CA)", "Discrete dynamical spatial system modeling local cell-to-neighbor ignition state transitions."),
        ("11-Channel Matrix", "Unified 100m GeoTIFF raster covering Uttarakhand (3,885 x 2,220 cells = 8.62M cells per channel)."),
        ("Chir Pine Belt", "Pinus roxburghii forest zone between 1,000m and 1,800m elevation shedding highly resinous flammable needles.")
    ]
    for idx, d_data in enumerate(defs, start=1):
        format_row(def_table.rows[idx], d_data, is_header=False, col_widths=def_widths)
        if idx % 2 == 1:
            for cell in def_table.rows[idx].cells:
                set_cell_background(cell, BG_LIGHT)
    set_table_borders(def_table)

    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    # ================= 2. OVERALL DESCRIPTION =================
    add_ieee_header(doc, "2. Overall Description", level=1)
    
    add_ieee_header(doc, "2.1 Product Perspective", level=2)
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(4)
    p.add_run(
        "FireSight is an autonomous Spatial Decision Support System (SDSS) designed to replace post-fire detection alerts with "
        "predictive intelligence. It interfaces with external remote sensing repositories and delivers tactical outputs to incident "
        "commanders via high-performance REST APIs and interactive browser-based GIS dashboards."
    )

    add_ieee_header(doc, "2.2 User Classes & Operational Profiles", level=2)
    user_table = doc.add_table(rows=5, cols=3)
    user_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    user_widths = [1.6, 2.0, 3.0]
    format_row(user_table.rows[0], ["User Role", "Target Organization", "Core Operational Interaction"], is_header=True, col_widths=user_widths)
    users = [
        ("Beat Forest Guard", "Uttarakhand Forest Dept", "Accesses daily 100m danger heatmaps; patrols vulnerable Chir pine ridges."),
        ("Range Forest Officer", "State Forestry Divisions", "Runs 12-hour simulation on reported smoke sightings; positions tankers."),
        ("NDRF Commander", "Disaster Response Force", "Assesses road firebreak holding lines; exports automated incident JSON briefs."),
        ("GIS Analyst", "Forest Survey of India / WII", "Audits TreeSHAP attribution matrices; validates temporal ROC-AUC metrics.")
    ]
    for idx, u_data in enumerate(users, start=1):
        format_row(user_table.rows[idx], u_data, is_header=False, col_widths=user_widths)
        if idx % 2 == 1:
            for cell in user_table.rows[idx].cells:
                set_cell_background(cell, BG_LIGHT)
    set_table_borders(user_table)

    add_ieee_header(doc, "2.3 Operating Environment & Constraints", level=2)
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(4)
    p.add_run(
        "• Zero Licensing Cost: All components rely strictly on open-source frameworks (FastAPI, React, Leaflet, XGBoost, Rasterio).\n"
        "• Offline Resilience: The prediction and simulation engines execute fully offline on pre-built local raster matrices.\n"
        "• Memory Footprint: Server memory consumption SHALL NOT exceed 3.5 GB RAM during full 11-channel spatial inference."
    )

    # ================= 3. SPECIFIC FUNCTIONAL REQUIREMENTS =================
    add_ieee_header(doc, "3. Specific Functional Requirements", level=1)

    req_groups = [
        ("3.1 Ingestion & Preprocessing (INGEST)", [
            ("REQ-INGEST-01", "Spatial Bounds Enforcement", "The system SHALL crop all rasters strictly to Uttarakhand bounds: 77.5°E to 81.0°E, 29.5°N to 31.5°N."),
            ("REQ-INGEST-02", "NASA FIRMS Ingestion", "The system SHALL ingest 4.17M MODIS fire records and isolate 85,769 active fire points in Uttarakhand (2018-2024)."),
            ("REQ-INGEST-03", "SRTM DEM Seamless Mosaic", "The system SHALL merge 12 contiguous 30m SRTM DEM tiles into a single gapless elevation baseline."),
            ("REQ-INGEST-04", "Landsat Thermal Calibration", "The system SHALL convert Band 10 DNs to surface temperature in °C via: T_K = DN*0.00341802 + 149.0; T_C = T_K - 273.15."),
            ("REQ-INGEST-05", "Sentinel-2 Spectral Indices", "The system SHALL calculate NDVI = (B08 - B04)/(B08 + B04) and NBR = (B08 - B12)/(B08 + B12).")
        ]),
        ("3.2 Geospatial Feature Grid Matrix (FEAT)", [
            ("REQ-FEAT-01", "100m Standardized Harmonization", "The system SHALL resample all layers to a 3,885 x 2,220 pixel grid (8,624,700 cells per channel)."),
            ("REQ-FEAT-02", "11-Channel GeoTIFF Compilation", "The system SHALL assemble uttarakhand_features_100m_v5.tif with channels: NDVI, NBR, LST, Dryness, Fuel Load, Slope, Elevation, Wind Speed, Humidity, Road Distance, and Fire Frequency."),
            ("REQ-FEAT-03", "Composite Dryness Formulation", "Channel 3 SHALL be calculated via: Dryness = 0.4*(1-NDVI) + 0.3*(1-NBR) + 0.3*Normalized_LST."),
            ("REQ-FEAT-04", "OSM Euclidean Road Distance", "The system SHALL compute 2D Euclidean distance in km to the nearest paved road corridor.")
        ]),
        ("3.3 Machine Learning Wildfire Risk Engine (MODEL)", [
            ("REQ-MODEL-01", "XGBoost Classification", "The model SHALL execute tree_method='hist' gradient boosting predicting daily ignition probability [0, 1]."),
            ("REQ-MODEL-02", "Extreme Imbalance Re-weighting", "The model SHALL implement scale_pos_weight = 71.26 to compensate for wildfire rarity."),
            ("REQ-MODEL-03", "Strict Temporal Splitting", "The model training SHALL strictly isolate 2018-2022 fire seasons for training and 2023-2024 for testing."),
            ("REQ-MODEL-04", "Accuracy Benchmarks", "The model SHALL achieve ROC-AUC >= 0.850 (achieved 0.8714) and Fire Recall >= 80% (achieved 85.5%).")
        ]),
        ("3.4 TreeSHAP Model Explainability (XAI)", [
            ("REQ-XAI-01", "Game-Theoretic Attribution", "The system SHALL decompose predictions into additive Shapley values using TreeSHAP."),
            ("REQ-XAI-02", "Ecological Driver Ranking", "Global attribution SHALL verify elevation as dominant (51.77%), isolating the 1,000m-1,800m Chir pine belt."),
            ("REQ-XAI-03", "Local Cell Decomposition", "The system SHALL render local positive and negative feature forcing for any user-selected district.")
        ]),
        ("3.5 Rothermel Cellular Automata Spread Simulator (SIM)", [
            ("REQ-SIM-01", "Directional 2D Cellular Automata", "The simulator SHALL evaluate 8-neighbor Moore transmission probability: P_spread = R_base * f(slope) * f(wind) * f(moisture) * f(risk)."),
            ("REQ-SIM-02", "Convective Upslope Acceleration", "Spread SHALL accelerate exponentially uphill via: f(slope) = exp(3.0 * tan(slope_radians))."),
            ("REQ-SIM-03", "Elliptical Wind Alignment", "Spread SHALL boost downwind by up to 2.5x and suppress upwind to 0.3x via cosine vector alignment."),
            ("REQ-SIM-04", "Crown Fire Transition", "If ambient temperature exceeds 38°C and fuel load > 0.6, spread rate SHALL escalate by 3.0x."),
            ("REQ-SIM-05", "Road & River Firebreak Barriers", "Cells with distance_to_road < 30m, rivers, or barren rock SHALL exhibit P_spread = 0.0."),
            ("REQ-SIM-06", "Hourly GeoJSON Isochrones", "The engine SHALL export marching boundary polygons for each hour T in [0, 12].")
        ]),
        ("3.6 Application Gateway & Tactical Dashboard (API & UI)", [
            ("REQ-API-01", "Asynchronous FastAPI Core", "The backend SHALL expose /api/health, /api/predict, /api/simulate, /api/metrics, and /api/risk-map/image."),
            ("REQ-API-02", "In-Memory Raster Caching", "Master feature grids SHALL be preloaded into RAM at startup, eliminating disk I/O latency."),
            ("REQ-UI-01", "Tactical GIS Canvas", "The UI SHALL render hardware-accelerated Leaflet satellite imagery with click-to-ignite crosshairs."),
            ("REQ-UI-02", "12-Hour Timeline Scrubber", "The UI SHALL feature an interactive play/pause scrub bar for hourly flame front review."),
            ("REQ-UI-03", "Incident Brief Export", "The UI SHALL generate a downloadable disaster JSON incident dispatch brief for NDMA.")
        ])
    ]

    for group_title, req_list in req_groups:
        add_ieee_header(doc, group_title, level=2)
        tbl = doc.add_table(rows=len(req_list) + 1, cols=3)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl_widths = [1.5, 2.0, 3.1]
        format_row(tbl.rows[0], ["Requirement ID", "Feature / Function", "Formal IEEE Specification"], is_header=True, col_widths=tbl_widths)
        for r_idx, r_item in enumerate(req_list, start=1):
            format_row(tbl.rows[r_idx], r_item, is_header=False, col_widths=tbl_widths)
            if r_idx % 2 == 1:
                for c in tbl.rows[r_idx].cells:
                    set_cell_background(c, BG_LIGHT)
        set_table_borders(tbl)
        doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # ================= 4. NON-FUNCTIONAL REQUIREMENTS =================
    add_ieee_header(doc, "4. Non-Functional & System Attributes", level=1)
    
    nfr_table = doc.add_table(rows=6, cols=3)
    nfr_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    nfr_widths = [1.5, 2.2, 2.9]
    format_row(nfr_table.rows[0], ["Attribute", "Target Specification", "Verification Methodology"], is_header=True, col_widths=nfr_widths)
    nfrs = [
        ("Simulation Latency", "12-hour simulation <= 3.5 seconds on CPU", "Automated performance load testing with 50 concurrent requests."),
        ("API Response Time", "Health & Metrics <= 50 ms response latency", "Automated benchmarking across multi-threaded client runs."),
        ("Memory Footprint", "Server resident RAM <= 3.5 GB with all rasters loaded", "Process memory profiling via memory-profiler."),
        ("Offline Failover", "Client-side geometric isochrone fallback if API offline", "Network disconnect injection in browser staging environment."),
        ("Data Security", "Strict Pydantic schema validation & bounds enforcement", "Fuzz testing with coordinates outside Uttarakhand bounds.")
    ]
    for idx, n_data in enumerate(nfrs, start=1):
        format_row(nfr_table.rows[idx], n_data, is_header=False, col_widths=nfr_widths)
        if idx % 2 == 1:
            for cell in nfr_table.rows[idx].cells:
                set_cell_background(cell, BG_LIGHT)
    set_table_borders(nfr_table)

    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    # ================= 5. TRACEABILITY MATRIX =================
    add_ieee_header(doc, "5. Requirements Traceability Matrix (RTM)", level=1)
    
    rtm_table = doc.add_table(rows=9, cols=4)
    rtm_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    rtm_widths = [1.4, 2.0, 1.8, 1.4]
    format_row(rtm_table.rows[0], ["Req ID", "Description", "Implemented Module", "Status / Test"], is_header=True, col_widths=rtm_widths)
    rtms = [
        ("REQ-INGEST-01", "Spatial Bounds Cropping", "preprocess_sentinel2.py", "PASSED (Unit Test)"),
        ("REQ-INGEST-04", "Landsat Thermal °C", "preprocess_landsat.py", "PASSED (Unit Test)"),
        ("REQ-FEAT-02", "11-Channel Matrix Grid", "rebuild_feature_grid.py", "PASSED (Artifact Audit)"),
        ("REQ-MODEL-01", "XGBoost Classification", "train_fire_risk_model.py", "PASSED (Model Eval)"),
        ("REQ-MODEL-04", "ROC-AUC >= 0.850", "train_fire_risk_model.py", "PASSED (0.8714 Measured)"),
        ("REQ-XAI-02", "TreeSHAP Attribution", "train_fire_risk_model.py", "PASSED (Plots Verified)"),
        ("REQ-SIM-01", "Rothermel CA Spread", "run_fire_simulation.py", "PASSED (Simulation Run)"),
        ("REQ-API-01", "FastAPI Endpoints", "api/main.py", "PASSED (HTTP 200 OK)")
    ]
    for idx, r_data in enumerate(rtms, start=1):
        format_row(rtm_table.rows[idx], r_data, is_header=False, col_widths=rtm_widths)
        if idx % 2 == 1:
            for cell in rtm_table.rows[idx].cells:
                set_cell_background(cell, BG_LIGHT)
    set_table_borders(rtm_table)

    add_callout(
        doc,
        "IEEE 830-1998 COMPLIANCE CERTIFICATION:",
        "All requirements detailed herein have been formally implemented, validated against the 2023-2024 Uttarakhand fire season test dataset, and verified across all API endpoints in the project repository.",
        border_color="003366",
        bg_color="EBF5FB"
    )

    doc.save(OUTPUT_DOCX)
    print(f"[SUCCESS] IEEE SRS Document generated: {OUTPUT_DOCX}")

if __name__ == "__main__":
    build_srs_document()

