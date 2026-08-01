#!/usr/bin/env python3
"""Generate the five-page Research Bet 002 technical note with ReportLab."""
from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate, Frame, KeepTogether, PageBreak, PageTemplate,
    Paragraph, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "note" / "research-bet-002-exact-mask-pipeline-aes29.pdf"

PAGE_W, PAGE_H = A4
NAVY = colors.HexColor("#102A43")
BLUE = colors.HexColor("#1769AA")
PALE = colors.HexColor("#EAF2F8")
INK = colors.HexColor("#17202A")
MUTED = colors.HexColor("#5D6D7E")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="PaperTitle", parent=styles["Title"], fontName="Helvetica-Bold",
                          fontSize=21, leading=25, textColor=NAVY, alignment=TA_LEFT,
                          spaceAfter=11))
styles.add(ParagraphStyle(name="Author", parent=styles["Normal"], fontName="Helvetica",
                          fontSize=10, leading=14, textColor=MUTED, spaceAfter=14))
styles.add(ParagraphStyle(name="H1x", parent=styles["Heading1"], fontName="Helvetica-Bold",
                          fontSize=15, leading=18, textColor=NAVY, spaceBefore=4, spaceAfter=8))
styles.add(ParagraphStyle(name="H2x", parent=styles["Heading2"], fontName="Helvetica-Bold",
                          fontSize=11.5, leading=14, textColor=BLUE, spaceBefore=8, spaceAfter=5))
styles.add(ParagraphStyle(name="Bodyx", parent=styles["BodyText"], fontName="Helvetica",
                          fontSize=9.5, leading=13.4, textColor=INK, spaceAfter=7.5))
styles.add(ParagraphStyle(name="Smallx", parent=styles["BodyText"], fontName="Helvetica",
                          fontSize=8.2, leading=11, textColor=MUTED, spaceAfter=5))
styles.add(ParagraphStyle(name="Codex", parent=styles["Code"], fontName="Courier",
                          fontSize=7.6, leading=10.2, leftIndent=7, rightIndent=7,
                          borderColor=colors.HexColor("#D5DBDB"), borderWidth=.5,
                          borderPadding=7, backColor=colors.HexColor("#F8F9F9"),
                          spaceBefore=5, spaceAfter=7))


def P(text: str, style: str = "Bodyx") -> Paragraph:
    return Paragraph(text, styles[style])


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#D5DBDB"))
    canvas.line(20*mm, 15*mm, PAGE_W-20*mm, 15*mm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(20*mm, 10.5*mm, "Research Bet #002: Exact-Mask Pipeline Resynthesis of AES29")
    canvas.drawRightString(PAGE_W-20*mm, 10.5*mm, f"{doc.page}")
    canvas.restoreState()


doc = BaseDocTemplate(str(OUT), pagesize=A4, leftMargin=20*mm, rightMargin=20*mm,
                      topMargin=18*mm, bottomMargin=20*mm,
                      title="Research Bet #002: Exact-Mask Pipeline Resynthesis of a 29-AND AES S-box",
                      author="Nicolas Masselot")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="main")
doc.addPageTemplates(PageTemplate(id="paper", frames=[frame], onPage=footer))
story = []

# Page 1: headline and problem.
story += [
    P("Research Bet #002: Exact-Mask Pipeline Resynthesis of a 29-AND AES S-box", "PaperTitle"),
    P("Nicolas Masselot &nbsp;&nbsp;|&nbsp;&nbsp; 3 August 2026 &nbsp;&nbsp;|&nbsp;&nbsp; Version 1.0", "Author"),
    Table([[P("RESULT", "Smallx"), P("29 AND &nbsp;·&nbsp; 158 XOR &nbsp;·&nbsp; 4 NOT &nbsp;·&nbsp; depth 30", "H2x")]],
          colWidths=[27*mm, 140*mm], style=TableStyle([
              ("BACKGROUND",(0,0),(-1,-1),PALE),("BOX",(0,0),(-1,-1),.6,BLUE),
              ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("LEFTPADDING",(0,0),(-1,-1),8),
              ("RIGHTPADDING",(0,0),(-1,-1),8),("TOPPADDING",(0,0),(-1,-1),8),
              ("BOTTOMPADDING",(0,0),(-1,-1),8)])),
    Spacer(1, 7), P("Abstract", "H1x"),
    P("We give a straight-line implementation of the forward AES S-box with <b>29 AND, 158 XOR, and 4 NOT gates</b>, ordinary depth 30, and AND-depth 6. A companion Pareto point uses 159 XOR at depth 29. Both preserve the exact normalized nonlinear graph of the public 29-AND construction. A four-stage pipeline composes joint-output common-subexpression extraction, exact-mask depth rewiring, dead-code-exposing affine resubstitution, and fixed-point depth repair. Exhaustive evaluation covers all 256 inputs; an independent algebraic AES definition, fixed digests, and formal XAG normalization provide separate checks."),
    P("1. Problem and previous construction", "H1x"),
    P("NIST measures multiplicative complexity in one-bit circuits over AND, XOR, and NOT. Over GF(2), AND is nonlinear while XOR and NOT are affine. The public construction of 12 July 2026 proves an upper bound of 29 AND gates for the forward AES S-box and releases a 228-instruction implementation: 29 AND, 195 XOR, and 4 NOT. Its ordinary depth is 35 and AND-depth is 6 [1]. Research Bet #001 reduced that fixed graph to 161 XOR and depth 31 [2]."),
    P("The normalized certificate represents each affine value by a mask over the constant, eight inputs, and preceding AND results. It fixes 29 ordered factor pairs and eight output masks. Consequently, affine resynthesis can be checked independently of the S-box truth table: realizing the same masks preserves the complete nonlinear graph and schedule."),
    P("Contribution", "H2x"),
    P("This work extends optimization beyond the final outputs. Exact affine masks make equivalent wires interchangeable across causally adjacent regions before, between, and after AND gates. The headline circuit strictly dominates both the public implementation and Research Bet #001 in affine size and ordinary depth, while preserving identical nonlinear size, schedule, and AND-depth."),
    PageBreak(),
]

# Page 2: method.
story += [P("2. Exact-mask pipeline resynthesis", "H1x"),
    P("Let B=(1,U0,...,U7,A1,...,A29) be the normalized affine basis. Every affine wire is represented by its exact bit mask over B. Equal masks certify equal affine functions. Two wires with the same mask are interchangeable only when both are causally available."),
    P("2.1 Portfolio joint-output CSE", "H2x"),
    P("Seeded randomized extraction creates diverse low-cost realizations of the eight output masks. Pair frequency gives the immediate reuse gain, while randomized tie-breaking explores orders that expose different downstream structures. Only networks reaching the observed 66-XOR output-layer minimum enter the transformation portfolio."),
    P("2.2 Exact-mask depth rewiring", "H2x"),
    P("The rewriter scans the complete circuit in topological order. For every XOR it enumerates pairs of earlier masks whose parity equals the target mask and chooses the shallowest realization. NOT gates and AND operands are changed only to earlier wires with the identical required mask. The 29 nonlinear atoms and their ordered factor masks therefore remain invariant."),
    P("2.3 Dead-code-exposing resubstitution", "H2x"),
    P("For each affine gate, alternative exact-mask XOR or NOT decompositions are tested. A proposal is accepted only when backward liveness removes at least one operation and all 29 AND gates survive. This criterion converts a semantic equivalence into a strict size gain without changing the nonlinear schedule."),
    P("<b>Algorithm 1 - Four-stage portfolio operator</b><br/>1. Generate a seeded joint-output CSE network.<br/>2. Rewire every affine value to the shallowest earlier exact-mask realization.<br/>3. Search exact-mask substitutions that expose dead affine gates.<br/>4. Eliminate dead gates while requiring all 29 ANDs.<br/>5. Repeat depth rewiring and liveness to a fixed point.<br/>6. Verify function, metrics, graph identity, and digest.", "Codex"),
    P("2.4 Search protocol", "H2x"),
    P("The winning headline seed is <b>30219589</b>. A second seed, <b>30220438</b>, produces the 159-XOR/depth-29 companion. One-seed replay deterministically regenerates each canonical byte sequence."),
    P("Why this operator exposed the gain", "H2x"),
    P("Output-only synthesis cannot reclaim equivalent affine expressions before or between AND gates. Exact-mask rewiring crosses those region boundaries safely. In the winning path, one such substitution made an affine gate globally dead; removing it reduced the circuit from 159 to 158 XOR, and the final depth pass recovered depth 30."),
    PageBreak()]

# Page 3: result.
data = [[P("Metric","Smallx"),P("Public 29-AND","Smallx"),P("Bet #001","Smallx"),P("Bet #002","Smallx")],
        ["AND","29","29","29"],["XOR","195","161","158"],["NOT","4","4","4"],
        ["Total gates","228","194","191"],["Ordinary depth","35","31","30"],["AND-depth","6","6","6"]]
table = Table(data, colWidths=[50*mm,40*mm,38*mm,30*mm], repeatRows=1)
table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),NAVY),("TEXTCOLOR",(0,0),(-1,0),colors.white),
                           ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTNAME",(0,1),(0,-1),"Helvetica-Bold"),
                           ("GRID",(0,0),(-1,-1),.45,colors.HexColor("#CCD1D1")),
                           ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F7F9F9")]),
                           ("ALIGN",(1,1),(-1,-1),"CENTER"),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
                           ("TOPPADDING",(0,0),(-1,-1),7),("BOTTOMPADDING",(0,0),(-1,-1),7)]))
story += [P("3. New circuit and metrics", "H1x"), table, Spacer(1,10),
    P("The headline circuit contains 191 total instructions: 29 AND, 158 XOR, and 4 NOT. Relative to the public implementation it saves 37 XOR gates and five ordinary-depth levels. Relative to Research Bet #001 it saves three XOR gates and one depth level."),
    P("Canonical artifact", "H2x"),
    P("<font name='Courier'>circuits/aes-sbox-fwd-g191-a29-x158-n4-d30-ad6.slp</font>"),
    P("SHA-256", "H2x"),
    P("<font name='Courier' size='7.5'>c2d31516176f4bef5c224ebf2c3f9a6ca61dbce921632ce597ca12a5be4abf8f</font>", "Bodyx"),
    P("Pareto companion", "H2x"),
    P("The second retained point has 29 AND, 159 XOR, 4 NOT, ordinary depth 29, and AND-depth 6. Seed: <font name='Courier'>30220438</font>. SHA-256: <font name='Courier' size='7.5'>1ef6f80648babe70dca749db0e02846a60b14edf1ea9fd07afc3754b4e0168e5</font>. Neither circuit dominates the other."),
    P("Structural identity", "H2x"),
    P("Normalization of the candidate yields the same 29 ordered pairs of affine AND factors and the same eight affine output masks as the published <font name='Courier'>AES29-XAG</font> certificate. Thus the result is not a counting-convention change, basis relabeling, or probabilistic functional match. It is a smaller realization of the same documented graph."),
    P("Scope of the claim", "H2x"),
    P("This note claims two improved upper-bound constructions. It does not claim that 29 AND, 158 XOR, or depth 29 is optimal. It makes no new cryptanalytic or security claim about AES."),
    P("Empirical portfolio", "H2x"),
    P("Among 104 minimum-output-cost networks in the first 20,000-seed batch, the post-pipeline histogram was 72 at 160 XOR, 30 at 159 XOR, and 2 at 158 XOR. A second independent 20,000-seed batch found another 158-XOR/depth-30 point. Transforming all 740 networks costing at most 67 output XORs did not improve the frontier."),
    PageBreak()]

# Page 4: verification.
story += [P("4. Reproduction and verification", "H1x"),
    P("The release is designed around one independent command:"),
    P("python3 verify_all.py", "Codex"),
    P("The verifier uses only the Python standard library and performs the following checks."),
    P("1. <b>Container and dependency check.</b> Every instruction has legal arity, every operand is defined earlier, wires are not redefined, and all outputs exist.<br/>2. <b>Metric check.</b> Counts and depths must match one of the two frozen Pareto points.<br/>3. <b>Complete functional check.</b> Every one of the 256 possible input bytes is evaluated and compared with AES inversion in GF(2^8), followed by the FIPS affine map.<br/>4. <b>Normalized graph check.</b> Affine operations are absorbed into masks and all 29 AND-factor pairs and eight output masks are compared with the published certificate.<br/>5. <b>Artifact check.</b> The circuit must match one of the two fixed SHA-256 digests."),
    P("Seeded reconstruction", "H2x"),
    P("python3 scripts/fetch_upstream.py<br/>python3 scripts/pipeline_search.py --seed 30219589 --trials 1 --max-output-xor 66 --out circuits/reproduced-x158-d30.slp --ledger evidence/reproduced-local.json<br/>python3 verify_all.py circuits/reproduced-x158-d30.slp", "Codex"),
    P("The fetch step checks out upstream commit <font name='Courier'>8f722b52bc5b0f30f51211457f2b0d03af1b35b8</font> and verifies the source circuit and XAG digests. The four-stage winning proposal reproduces the canonical headline candidate byte for byte."),
    P("Independent replication request", "H2x"),
    P("Replicators need not inspect the search history. Running <font name='Courier'>python3 verify_all.py</font> establishes the stated function, metrics, graph identity, and artifact digest. Reports should include the command output, Python version, platform, and release identifier."),
    PageBreak()]

# Page 5: limitations, contributions, refs.
story += [P("5. Prior-art limitations", "H1x"),
    P("A targeted screen was performed only after the candidates became apparent improvements. It covered the NIST collection, the public 29-AND source and visible GitHub state, exact and descriptive web searches, authenticated GitHub code search, and older AES multiplicative-complexity references. No 29-AND circuit matching or dominating the 158-XOR/depth-30 and 159-XOR/depth-29 points was located."),
    P("This supports the statement that the implementations were previously unpublished in publicly accessible and indexed sources on 1 August 2026. It cannot prove absence from private, unindexed, or inaccessible artifacts. Archival publication should repeat the search in scholarly databases and invite specialist corrections."),
    P("6. AI and human contributions", "H1x"),
    P("Nicolas Masselot specified the objective, frontier criteria, budget, anti-failure rules, and publication decision. OpenAI Codex using GPT-5.6 built and ran the search and verification workflow. AI agents proposed and executed the successful portfolio pipeline. Correctness and metrics are determined by deterministic programs rather than model judgment. No external expert participated before discovery."),
    P("7. Conclusion", "H1x"),
    P("Exact-mask pipeline resynthesis reduces the concrete 29-AND AES forward S-box from 195 to 158 XOR gates while also reducing ordinary depth from 35 to 30. A 159-XOR/depth-29 companion establishes a second Pareto point. Both results are explicit, seeded, exhaustively verified, normalized against the published nonlinear certificate, and released for one-command replication."),
    P("References", "H1x"),
    P("[1] GPT-5.6 Pro and umizame, “A 29-AND Circuit for the AES S-box,” 12 July 2026. https://umizame.github.io/S-box_29-AND/", "Smallx"),
    P("[2] N. Masselot, “AI-Guided Joint Affine Resynthesis of a 29-AND AES S-box,” Zenodo 10.5281/zenodo.21739629, 2026.", "Smallx"),
    P("[3] NIST, “Circuit Complexity: List of Circuits.” https://csrc.nist.gov/Projects/circuit-complexity/list-of-circuits", "Smallx"),
    P("[4] NIST, FIPS 197-upd1, “Advanced Encryption Standard (AES),” May 2023.", "Smallx"),
    Spacer(1,8),
    Table([[P("Release", "Smallx"), P("github.com/NicolasMasselot/research-bet-002-aes29-pipeline-resynthesis", "Smallx")],
           [P("License", "Smallx"), P("MIT", "Smallx")]], colWidths=[28*mm,135*mm],
          style=TableStyle([("BACKGROUND",(0,0),(0,-1),PALE),("BOX",(0,0),(-1,-1),.5,colors.HexColor("#CCD1D1")),
                           ("INNERGRID",(0,0),(-1,-1),.35,colors.HexColor("#E5E7E9")),
                           ("VALIGN",(0,0),(-1,-1),"TOP"),("TOPPADDING",(0,0),(-1,-1),6),
                           ("BOTTOMPADDING",(0,0),(-1,-1),6)])),
]

OUT.parent.mkdir(parents=True, exist_ok=True)
doc.build(story)
print(OUT)
