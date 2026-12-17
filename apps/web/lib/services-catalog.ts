import type { PillarId } from "./adg-data";

export interface ServiceComparisonRow {
  specification: string;
  optionA: string;
  optionB: string;
  guidance: string;
}

export interface ServiceAeoSection {
  question: string;
  answer: string;
}

export interface ServiceDefinition {
  slug: string;
  pillar: PillarId;
  code: string;
  title: string;
  shortTitle: string;
  seoTitle: string;
  seoDescription: string;
  serviceType: string;
  localHeadline: string;
  localContextNote: string;
  summary: string;
  diagramVariant:
    | "led-fascia"
    | "3d-letter"
    | "acp-cladding"
    | "cnc-jali"
    | "commercial-interior"
    | "metal-frame"
    | "retail-system"
    | "hospitality-space"
    | "office-system"
    | "custom-furniture";
  comparisonTitle: string;
  comparisonHeaders: readonly [string, string, string, string];
  comparisonRows: readonly ServiceComparisonRow[];
  aeoSections: readonly ServiceAeoSection[];
  quotationChecklist: readonly string[];
  faqs: readonly { question: string; answer: string }[];
  relatedSlugs: readonly string[];
}

export const PRIORITY_SERVICES: readonly ServiceDefinition[] = [
  {
    slug: "led-signage-kolkata",
    pillar: "signage-branding",
    code: "SRV-01",
    title: "LED Signage in Kolkata",
    shortTitle: "LED Signage",
    seoTitle: "LED Signage Manufacturer in Kolkata | Custom Architectural & Retail Fascia — ADG",
    seoDescription:
      "Design, fabrication, and installation of commercial LED signage in Kolkata by AD Graphics & Company. Weather-sealed channel letters, backlit fascia, and shopfront branding.",
    serviceType: "LED Signage Manufacturing and Installation",
    localHeadline: "Engineered LED signage systems for Kolkata storefronts and commercial towers.",
    localContextNote:
      "Designed for high-visibility corridors across Park Street, Camac Street, Salt Lake Sector V, New Town, and Ballygunge—where monsoon humidity and facade glare demand sealed LED modules and clean driver concealment. For retail owners seeking a durable দোকান বা শোরুমের এলইডি সাইনবোর্ড (LED signboard), substrate sealing matters as much as brightness.",
    summary:
      "ADG manufactures frontlit, halo-lit, edge-lit, and fascia-integrated LED signage built on structural steel sub-frames with IP-rated LED modules and accessible power distribution.",
    diagramVariant: "led-fascia",
    comparisonTitle: "LED Illumination Architecture Comparison",
    comparisonHeaders: ["Parameter", "Frontlit Acrylic Face", "Halo / Backlit Metal", "Engineering Guidance"],
    comparisonRows: [
      {
        specification: "Primary Visual Effect",
        optionA: "Direct luminous face for long-distance legibility",
        optionB: "Warm architectural wall-wash halo behind opaque metal",
        guidance: "Frontlit suits main road traffic; halo-lit suits hospitality & heritage facades.",
      },
      {
        specification: "Return & Housing",
        optionA: "Aluminium profile, SS 304, or laser-cut acrylic return",
        optionB: "Brushed or PVD-coated SS 304 / powder-coated MS",
        guidance: "SS 304 resists monsoon corrosion better than mild steel on exposed exteriors.",
      },
      {
        specification: "Electrical & Driver Access",
        optionA: "Concealed ventilated tray or indoor service box",
        optionB: "Standoff-mounted letter wiring into rear ACP cavity",
        guidance: "Always keep SMPS drivers accessible for future maintenance without dismantling letters.",
      },
    ],
    aeoSections: [
      {
        question: "What is commercial LED signage?",
        answer:
          "Commercial LED signage combines precision-fabricated letterforms, lightboxes, or architectural fascia panels with low-voltage solid-state LED modules and regulated power supplies (SMPS) to deliver consistent day-and-night brand visibility.",
      },
      {
        question: "What applications does LED signage serve?",
        answer:
          "Applications include retail showroom fascia, corporate building identification, restaurant and cafe storefronts, clinic and diagnostic centre boards, bank branches, mall inline store fronts, and interior reception feature walls.",
      },
      {
        question: "What materials are available for LED signage?",
        answer:
          "Common builds pair cast acrylic (typically 3mm–8mm), stainless steel (SS 304 brushed, mirror, or PVD finishes), aluminium composite panels (ACP), galvanised or mild steel structural framing, and weather-sealed LED modules with IP65/IP67 outdoor power supplies.",
      },
      {
        question: "What affects the cost of LED signage in Kolkata?",
        answer:
          "Cost depends on overall width and letter height, letter depth and stroke complexity, material grade (acrylic vs SS 304 vs brass finish), ACP backing or fascia framing scope, mounting height requiring scaffolding, and outdoor IP-rated power supply specifications.",
      },
      {
        question: "What information is required for an LED signage quotation?",
        answer:
          "Share your facade width and height, site photograph, brand logo in vector format (.AI, .CDR, .PDF, or .EPS), site locality in Kolkata, mounting surface condition, and whether electrical supply is already terminated at the fascia.",
      },
      {
        question: "How does ADG fabricate LED signage?",
        answer:
          "At our 8A, Ripon Street facility, vector artwork is converted into CNC/laser nesting files, returns are formed and welded or bonded, internal surfaces are light-baffled for uniform diffusion, LED modules are laid out by stroke density, and assemblies are bench-tested before dispatch.",
      },
      {
        question: "What affects on-site installation in Kolkata?",
        answer:
          "Installation depends on wall or glazing load-bearing capacity, overhead signage projection clearance, building management permissions, night-work windows on busy commercial roads, and safe weatherproof cable routing.",
      },
      {
        question: "What is the typical LED signage project workflow?",
        answer:
          "ADG follows a six-stage workflow: Discover (site survey & electrical check), Design (scaled facade visual), Engineer (shop drawing & frame section), Fabricate (workshop build & soak test), Install (anchoring & commissioning), and Deliver (final illumination check).",
      },
      {
        question: "What should a buyer consider before choosing an LED signage manufacturer?",
        answer:
          "Verify acrylic cast vs extruded grade, stainless steel alloy grade (304 vs 202 for exterior moisture), SMPS surge protection and ventilation access, uniform LED module spacing (avoiding hotspots), and whether the vendor fabricates in-house.",
      },
    ],
    quotationChecklist: [
      "Approximate facade span (width x height in feet or mm)",
      "Straight-on daytime photo of the storefront or reception wall",
      "Vector brand logo file (.AI / .PDF / .DXF)",
      "Site locality in Kolkata & mounting height",
    ],
    faqs: [
      {
        question: "Can ADG survey our Kolkata storefront before finalising the LED board size?",
        answer:
          "Yes. Our team conducts physical site measurements to verify structural fixing points, sightlines, and power termination before issuing final shop drawings.",
      },
      {
        question: "Why do some outdoor LED signs show uneven bright spots or fail during monsoon?",
        answer:
          "Hotspots occur when LED module pitch does not match letter depth, while monsoon failures stem from unsealed drivers or inadequate drainage weep holes in letter returns.",
      },
    ],
    relatedSlugs: [
      "3d-letter-signage-kolkata",
      "acp-signage-cladding-kolkata",
      "retail-signage-branding",
    ],
  },
  {
    slug: "3d-letter-signage-kolkata",
    pillar: "signage-branding",
    code: "SRV-02",
    title: "3D Letter Signage in Kolkata",
    shortTitle: "3D Letter Signage",
    seoTitle: "3D Acrylic & Stainless Steel Letter Signage in Kolkata — ADG",
    seoDescription:
      "Precision 3D acrylic letters, brushed stainless steel channel letters, and titanium-finish metal signage fabricated in Kolkata by AD Graphics & Company.",
    serviceType: "3D Channel Letter Signage Fabrication",
    localHeadline: "Precision-formed 3D acrylic, stainless steel, and architectural metal letterforms.",
    localContextNote:
      "Built for commercial lobbies, boutique facades, jewellery showrooms, and corporate offices across Kolkata—combining crisp laser/CNC contours with clean concealed stud or fascia mounting.",
    summary:
      "ADG engineers 3D raised letters in cast acrylic, SS 304, aluminium channel, and layered composite profiles—available non-illuminated, frontlit, or halo-lit.",
    diagramVariant: "3d-letter",
    comparisonTitle: "3D Letter Material Specification Guide",
    comparisonHeaders: ["Material System", "Visual Character", "Best Environments", "Maintenance Profile"],
    comparisonRows: [
      {
        specification: "Cast Acrylic 3D Letters",
        optionA: "Gloss or matte pigment, razor-sharp CNC/laser edge",
        optionB: "Indoor reception walls, clinics, retail signage",
        guidance: "Lightweight; ideal for vibrant brand colours and front-illuminated faces.",
      },
      {
        specification: "SS 304 Metal Letters",
        optionA: "Brushed hairline, mirror chrome, or PVD gold/bronze",
        optionB: "Exterior facades, corporate towers, hotels, jewellery stores",
        guidance: "Superior structural rigidity and corrosion resistance in coastal/monsoon air.",
      },
      {
        specification: "Acrylic + Metal Hybrid",
        optionA: "SS return housing with translucent opal acrylic face",
        optionB: "High-street storefronts needing crisp day & night contrast",
        guidance: "Balances metallic permanence with full-face night illumination.",
      },
    ],
    aeoSections: [
      {
        question: "What is 3D letter signage?",
        answer:
          "3D letter signage consists of individually fabricated dimensional characters, logos, and emblems with physical depth (returns), mounted directly onto a wall, glass partition, or cladding panel rather than printed on a flat sheet.",
      },
      {
        question: "What applications does 3D letter signage serve?",
        answer:
          "It is widely used for corporate reception backdrops, retail shopfront fascia, restaurant nameboards, hotel lobbies, directional wayfinding headers, and residential or commercial building names.",
      },
      {
        question: "What materials are available for 3D letters?",
        answer:
          "Options include solid CNC-cut cast acrylic (5mm–20mm), fabricated hollow acrylic channel letters, stainless steel (SS 304 brushed, mirror, or PVD-coated), powder-coated aluminium, and brass-finished metal letters.",
      },
      {
        question: "What affects the cost of 3D letter signage?",
        answer:
          "Pricing is driven by total running inches/height of characters, stroke thickness, material type (solid acrylic vs fabricated SS 304), PVD surface coating, lighting style (non-lit vs frontlit vs halo-lit), and standoff mounting hardware.",
      },
      {
        question: "What information is required for a 3D letter quotation?",
        answer:
          "Provide the exact text or vector logo, desired letter height or overall logo width, wall/substrate material (brick, marble, glass, ACP, or wood), indoor vs outdoor exposure, and preferred illumination style.",
      },
      {
        question: "How does 3D letter fabrication work?",
        answer:
          "Faces and backs are cut via CNC router or precision fibre laser, side returns are rolled and laser-welded or chemically bonded to exact depth, surfaces are hand-finished or brushed, and mounting templates (1:1 plotting stencils) are generated for accurate spacing.",
      },
      {
        question: "What affects installation of 3D letters?",
        answer:
          "Wall flatness, fragile surfaces like stone cladding or toughened glass (requiring silicone + spacer strategies rather than heavy drilling), and concealed low-voltage cable routing for illuminated letters.",
      },
      {
        question: "What is the typical workflow for 3D letter projects?",
        answer:
          "Survey & wall substrate inspection -> scaled typography proof -> material & finish sample confirmation -> workshop fabrication -> 1:1 template alignment & mounting -> final cleaning and light test.",
      },
      {
        question: "What should buyers verify before ordering 3D letters?",
        answer:
          "Confirm whether stainless steel is genuine SS 304 for outdoor installations, check seam cleanliness along curved returns, and verify that a full-scale paper template is used on site so kerning matches your brand guidelines.",
      },
    ],
    quotationChecklist: [
      "Exact wordmark / logo in vector format",
      "Target overall width or individual letter height",
      "Wall surface type (ACP, marble, concrete, glass, timber)",
      "Illumination choice (non-lit, frontlit, or halo-lit)",
    ],
    faqs: [
      {
        question: "Can 3D letters be mounted on glass partitions or marble reception walls?",
        answer:
          "Yes. On marble or stone we use precision pin-drilling with brass/SS standoffs, and on glass we use high-bond optical adhesives paired with rear backing plates where required.",
      },
      {
        question: "How do you prevent misaligned spacing during installation?",
        answer:
          "Every 3D letter set leaves our Ripon Street workshop with a 1:1 CNC-plotted mounting stencil matching exact kerning and baseline alignment.",
      },
    ],
    relatedSlugs: [
      "led-signage-kolkata",
      "acp-signage-cladding-kolkata",
      "custom-metal-fabrication",
    ],
  },
  {
    slug: "acp-signage-cladding-kolkata",
    pillar: "signage-branding",
    code: "SRV-03",
    title: "ACP Signage and Cladding in Kolkata",
    shortTitle: "ACP Signage & Cladding",
    seoTitle: "ACP Signage & Commercial Facade Cladding in Kolkata — ADG",
    seoDescription:
      "Aluminium Composite Panel (ACP) fascia signage, commercial building cladding, and CNC-routed cassette framing in Kolkata by AD Graphics & Company.",
    serviceType: "ACP Signage and Architectural Cladding",
    localHeadline: "Architectural ACP fascia, concealed sub-frames, and weather-sealed commercial elevations.",
    localContextNote:
      "Ideal for transforming older commercial storefronts across Kolkata into crisp, monolithic brand elevations—engineered with rust-protected steel framing and UV-stable PVDF exterior ACP sheets.",
    summary:
      "ADG designs, routes, folds, and installs structural ACP fascia systems and exterior cladding cassettes integrated seamlessly with 3D illuminated signage.",
    diagramVariant: "acp-cladding",
    comparisonTitle: "ACP Grade & Fascia Construction Matrix",
    comparisonHeaders: ["Specification", "Interior / Standard Grade", "Exterior Architectural Grade", "ADG Engineering Standard"],
    comparisonRows: [
      {
        specification: "Sheet Thickness & Skin",
        optionA: "3mm panel with 0.15–0.25mm aluminium skin",
        optionB: "4mm panel with 0.50mm aluminium skin",
        guidance: "Exterior facades facing direct sun and wind load require thicker 4mm structural panels.",
      },
      {
        specification: "Surface Coating",
        optionA: "Polyester (PE) matte or metallic finish",
        optionB: "PVDF coating for UV and colour retention",
        guidance: "PVDF resists chalking and fading under Kolkata summer UV exposure.",
      },
      {
        specification: "Jointing & Sub-Frame",
        optionA: "Direct dry-joint or decorative groove trim",
        optionB: "CNC V-grooved tray cassettes on primed MS/aluminium grid",
        guidance: "Tray cassettes conceal raw edges and accommodate thermal expansion cleanly.",
      },
    ],
    aeoSections: [
      {
        question: "What is ACP signage and cladding?",
        answer:
          "ACP (Aluminium Composite Panel) signage uses rigid multi-layer panels—two aluminium skins bonded to a mineral or polymer core—mounted over a structural steel or aluminium framework to form a clean architectural fascia that carries 3D letters or backlit graphics.",
      },
      {
        question: "What applications does ACP signage and cladding serve?",
        answer:
          "Applications include full retail storefront makeovers, commercial building entrances, bank and showroom fascia bands, petrol station and corporate canopies, column wraps, and interior feature wall cladding.",
      },
      {
        question: "What materials and finishes are available?",
        answer:
          "ACP sheets are available in solid matte, brushed metallic, stone/concrete textures, timber-grain laminates, and high-gloss finishes, mounted onto hot-dip galvanised or epoxy-primed steel tubular frames with weatherproof silicone-sealed joints.",
      },
      {
        question: "What affects the cost of ACP signage and cladding?",
        answer:
          "Cost depends on total surface area in square feet, ACP sheet thickness and PVDF vs PE coating, structural steel framing depth, number of recessed sign boxes or CNC-routed illuminated cutouts, and scaffolding height.",
      },
      {
        question: "What information is required for an ACP cladding quotation?",
        answer:
          "Provide elevation width, height, and return depth, current building facade photos, preferred finish (solid matte, metallic, wood-grain, or CNC-routed backlit), and whether signage lettering is included in the same scope.",
      },
      {
        question: "How does ACP fabrication work?",
        answer:
          "Panels are measured against the site structural frame, CNC V-grooved along fold lines, bent into crisp rigid trays with corner gussets, and fitted with concealed cleats—avoiding exposed face screws wherever possible.",
      },
      {
        question: "What affects ACP installation?",
        answer:
          "Existing masonry integrity for anchor bolts, parapet plumbness, expansion gap spacing (typically 8–12mm weather-silicone grooves), concealed rainwater flashing along the top edge, and access for shutter boxes or AC outdoor units.",
      },
      {
        question: "What is the typical ACP fascia project workflow?",
        answer:
          "Facade laser survey & structural assessment -> elevation CAD layout showing panel joint lines -> workshop sub-frame welding & CNC panel grooving -> site frame erection -> cassette hanging, silicone sealing & 3D letter mounting.",
      },
      {
        question: "What should buyers evaluate when choosing an ACP contractor?",
        answer:
          "Check sub-frame tube gauge and anti-rust priming, verify genuine PVDF exterior sheet grades, insist on clean CNC-routed tray folds instead of raw butt-joints, and ensure top-edge flashing prevents water seepage behind the fascia.",
      },
    ],
    quotationChecklist: [
      "Facade elevation dimensions (length, height, projection depth)",
      "Photos of existing storefront walls, beams, and rolling shutters",
      "Preferred ACP colour/texture and whether signage letters are included",
      "Site location and working-hour constraints",
    ],
    faqs: [
      {
        question: "Can ACP cladding cover uneven brick walls or old storefront fixtures?",
        answer:
          "Yes. Because ACP cassettes sit on an engineered steel or aluminium sub-frame, the finished fascia creates a true plumb, flat architectural plane over uneven masonry and conceals conduits.",
      },
      {
        question: "Can ACP panels incorporate concealed shutter access or LED backlit cutouts?",
        answer:
          "Yes. We engineer hinged or removable cassette panels for rolling shutter maintenance and CNC-routed acrylic-backed cutouts for illuminated signage.",
      },
    ],
    relatedSlugs: [
      "led-signage-kolkata",
      "3d-letter-signage-kolkata",
      "cnc-jali-cutting-kolkata",
    ],
  },
  {
    slug: "cnc-jali-cutting-kolkata",
    pillar: "fabrication-engineering",
    code: "SRV-04",
    title: "CNC Jali Cutting in Kolkata",
    shortTitle: "CNC Jali Cutting",
    seoTitle: "CNC Jali Cutting & Architectural Decorative Panels in Kolkata — ADG",
    seoDescription:
      "Precision CNC jali cutting in MDF, WPC, ACP, acrylic, and metal for architectural screens, facade louvers, and commercial interiors in Kolkata.",
    serviceType: "CNC Jali Cutting and Decorative Panel Fabrication",
    localHeadline: "Precision CNC-routed architectural screens, facade jalis, and bespoke patterned panels.",
    localContextNote:
      "Engineered at our Ripon Street workshop for architects, interior designers, restaurants, offices, and facade contractors across Kolkata needing repeatable geometric precision (জালি কাটিং ও ডেকোরেটিভ প্যানেল) with framed installation readiness.",
    summary:
      "ADG performs precision CNC routing and decorative jali fabrication across interior and exterior substrates—complete with structural framing, edge finishing, and site installation.",
    diagramVariant: "cnc-jali",
    comparisonTitle: "CNC Jali Substrate & Application Matrix",
    comparisonHeaders: ["Substrate", "Typical Thickness", "Best Environments", "Finishing & Framing"],
    comparisonRows: [
      {
        specification: "WPC / PVC Foam Board",
        optionA: "12mm – 24mm",
        optionB: "Damp-prone interiors, partitions, ceiling clouds",
        guidance: "Termite-proof and moisture-resistant; accepts PU spray paint cleanly.",
      },
      {
        specification: "MDF / HDF",
        optionA: "8mm – 25mm",
        optionB: "Dry indoor feature walls, reception screens, mandir/hospitality panels",
        guidance: "Crisp machined bevels; requires thorough primer sealing before PU/deco finish.",
      },
      {
        specification: "ACP / Aluminium / MS",
        optionA: "3mm – 4mm ACP / 2mm–6mm Metal",
        optionB: "Building exterior facades, balcony privacy screens, stair railings",
        guidance: "Exterior durability; requires tubular perimeter frame for wind-load rigidity.",
      },
    ],
    aeoSections: [
      {
        question: "What is CNC jali cutting?",
        answer:
          "CNC jali cutting is computer-controlled subtractive routing or laser profiling that carves intricate geometric, Islamic, parametric, or custom brand-inspired lattice patterns into architectural sheet materials with sub-millimetre repeatability.",
      },
      {
        question: "What applications do CNC jali panels serve?",
        answer:
          "Applications include restaurant and office partitions, building facade sun-screens, staircase balustrades, acoustic/backlit ceiling features, retail display backdrops, and hospitality privacy screens.",
      },
      {
        question: "What materials can be CNC cut for jali panels?",
        answer:
          "ADG fabricates jali screens in WPC, HDHMR/MDF, cast acrylic, solid wood/ply, ACP (Aluminium Composite Panel), aluminium sheet, stainless steel, and mild steel.",
      },
      {
        question: "What affects the cost of CNC jali cutting?",
        answer:
          "Cost depends on sheet material and thickness, pattern density (total linear cutting path and machine time), whether structural perimeter framing and PU/powder-coating finishes are included, and on-site installation complexity.",
      },
      {
        question: "What information is needed for a CNC jali quotation?",
        answer:
          "Share panel width and height, quantity, preferred material and thickness, indoor vs outdoor placement, pattern style or DXF/CAD/vector file, and whether you need raw cut sheets or framed, finished, and installed screens.",
      },
      {
        question: "How does CNC jali fabrication work at ADG?",
        answer:
          "Artwork is audited for minimum bridge thickness (preventing fragile breaks), toolpaths are nested for minimal waste, sheets are CNC routed or laser cut, edges are deburred/sanded, and panels are integrated into steel or timber frames before finishing.",
      },
      {
        question: "What affects CNC jali installation?",
        answer:
          "Span stiffness (large jali sheets bow without mid-stiffeners or perimeter channels), thermal expansion on exterior facades, floor-to-ceiling plumbness, and concealed cleat or pin-fixings.",
      },
      {
        question: "What is the typical CNC jali project workflow?",
        answer:
          "Pattern & bridge-strength check -> site opening measurement -> CAD panel division & joint planning -> CNC machining & edge sanding -> framing & PU/powder coat finishing -> site anchoring.",
      },
      {
        question: "What should buyers watch for when sourcing CNC jali panels?",
        answer:
          "Avoid overly thin bridge ribs in brittle materials, insist on sealed edges for interior MDF/HDHMR in Kolkata's humid climate, and verify frame support for spans taller than 8 feet.",
      },
    ],
    quotationChecklist: [
      "Opening dimensions (height x width) and panel count",
      "Material & thickness preference (WPC, HDHMR, ACP, or Metal)",
      "Pattern reference image or CAD/DXF vector file",
      "Scope: cutting only vs framed, finished, and installed",
    ],
    faqs: [
      {
        question: "Can ADG convert an architect's sketch or reference photo into a cut-ready DXF?",
        answer:
          "Yes. Our studio drafts clean CAD vector patterns calibrated to actual material bridge strength and sheet sizes before machining.",
      },
      {
        question: "Which jali material lasts best outdoors in Kolkata?",
        answer:
          "For exterior facades, 4mm exterior-grade ACP, powder-coated aluminium, or laser-cut SS/MS on framed sub-structures perform significantly better than wood-fibre boards.",
      },
    ],
    relatedSlugs: [
      "custom-metal-fabrication",
      "acp-signage-cladding-kolkata",
      "commercial-interior-design-execution-kolkata",
    ],
  },
  {
    slug: "commercial-interior-design-execution-kolkata",
    pillar: "spaces-interiors",
    code: "SRV-05",
    title: "Commercial Interior Design and Execution in Kolkata",
    shortTitle: "Commercial Interiors",
    seoTitle: "Commercial Interior Design & Turnkey Execution in Kolkata — ADG",
    seoDescription:
      "End-to-end commercial interior design, custom fabrication, and turnkey execution for retail, hospitality, and office spaces in Kolkata by AD Graphics & Company.",
    serviceType: "Commercial Interior Design and Build Execution",
    localHeadline: "Design-to-fabrication commercial interiors built under single-team accountability.",
    localContextNote:
      "Serving commercial corridors across Park Street, Salt Lake Sector V, New Town, Camac Street, and Alipore—integrating interior fit-out, bespoke millwork, metal features, and environmental branding without vendor handoff friction.",
    summary:
      "ADG executes commercial interiors from spatial planning and architectural detailing to custom workshop fabrication, on-site civil/MEP coordination, and branded handover.",
    diagramVariant: "commercial-interior",
    comparisonTitle: "Execution Scope Alignment",
    comparisonHeaders: ["Workstream", "Design & Planning Studio", "Ripon St. Fabrication Unit", "Site Outcome"],
    comparisonRows: [
      {
        specification: "Spatial & Feature Architecture",
        optionA: "2D zoning, elevations, lighting & material schedules",
        optionB: "Bespoke feature walls, partitions & reception counters",
        guidance: "Zero translation loss between architectural drawing and fabricated joinery.",
      },
      {
        specification: "Environmental Branding",
        optionA: "Wayfinding placement & focal wall typography",
        optionB: "3D logos, backlit panels & custom wall graphics",
        guidance: "Branding is built into the wall substrate rather than bolted on as an afterthought.",
      },
      {
        specification: "Site Execution & Fit-Out",
        optionA: "BOQ scheduling & finish quality audits",
        optionB: "Pre-finished modular assemblies brought ready for site install",
        guidance: "Workshop pre-fabrication reduces dusty site work and tightens mall/office handover timelines.",
      },
    ],
    aeoSections: [
      {
        question: "What is design-build commercial interior execution?",
        answer:
          "Design-build commercial interior execution unites spatial design, technical engineering, custom furniture and architectural feature fabrication, and on-site fit-out under a single accountable company.",
      },
      {
        question: "What commercial spaces does ADG execute?",
        answer:
          "ADG serves retail stores, restaurants and cafes, corporate offices, medical clinics, showrooms, and commercial reception lobbies across Kolkata and West Bengal.",
      },
      {
        question: "What materials and systems are used in ADG interiors?",
        answer:
          "Builds combine marine/BWR plywood, HDHMR, solid timber, veneers, high-pressure laminates, PU coatings, brushed stainless steel, powder-coated MS frames, fluted panels, acoustic surfaces, architectural glass, and integrated LED lighting.",
      },
      {
        question: "What affects commercial interior execution cost?",
        answer:
          "Total investment depends on carpet area (sq. ft.), existing bare-shell vs renovation condition, MEP/HVAC/fire scope, custom millwork and metalwork density, finish grade (laminate vs veneer/PU/stone), and night-work mall/building regulations.",
      },
      {
        question: "What information is required for an interior execution quotation?",
        answer:
          "Share site floor plan or carpet area, Kolkata site address, current site photos or architectural drawings if available, target business type, functional room list, and target launch window.",
      },
      {
        question: "How does combined design and workshop fabrication improve quality?",
        answer:
          "Counters, display units, metal frames, CNC screens, and branding elements are fabricated and dry-fitted at our 8A, Ripon Street facility while civil/electrical prep runs on site—improving joinery precision and compressing site timelines.",
      },
      {
        question: "What affects commercial interior installation in Kolkata?",
        answer:
          "Building society or mall fit-out rules (freight lift dimensions, acoustic work hours), moisture protection on ground-floor heritage walls, concealed electrical load balancing, and fire-exit compliance.",
      },
      {
        question: "What is the typical commercial interior project workflow?",
        answer:
          "Site survey & brief -> concept layout & material palette -> detailed BOQ & working drawings -> parallel site MEP prep + Ripon St. workshop fabrication -> site assembly, lighting & branding integration -> snagging & handover.",
      },
      {
        question: "What should commercial clients check before hiring an interior contractor?",
        answer:
          "Review itemised BOQ material specifications (plywood grade, hardware brands, metal thickness), check whether custom fixtures and signage are fabricated in-house or subcontracted, and confirm single-point supervision on site.",
      },
    ],
    quotationChecklist: [
      "Site carpet area (sq. ft.) and Kolkata neighbourhood",
      "Floor plan or site walkthrough photos",
      "Space type (retail, office, hospitality, clinic, showroom)",
      "Scope needed: design + execution or execution from existing drawings",
    ],
    faqs: [
      {
        question: "Can ADG execute interiors from drawings prepared by our external architect?",
        answer:
          "Yes. We collaborate closely with architects as a specialist design-build and fabrication execution partner, translating architectural GFC drawings into workshop shop drawings and turnkey site delivery.",
      },
      {
        question: "Does ADG handle interior branding and exterior storefront signage in the same contract?",
        answer:
          "Yes. Integrating interior fit-out with exterior fascia and indoor wayfinding ensures cohesive finishes and unified schedules.",
      },
    ],
    relatedSlugs: [
      "restaurant-hospitality-interiors",
      "office-interior-solutions",
      "custom-furniture-fabrication",
    ],
  },
  {
    slug: "custom-metal-fabrication",
    pillar: "fabrication-engineering",
    code: "SRV-06",
    title: "Custom Metal Fabrication",
    shortTitle: "Custom Metal Fabrication",
    seoTitle: "Custom Metal Fabrication & Architectural Steelwork in Kolkata — ADG",
    seoDescription:
      "Bespoke mild steel, stainless steel (SS 304/316), and aluminium architectural fabrication, structural frames, retail fixtures, and custom structures in Kolkata.",
    serviceType: "Custom Architectural Metal Fabrication",
    localHeadline: "Structural steelwork, architectural brass/SS detailing, and bespoke metal assemblies.",
    localContextNote:
      "Fabricated at 8A, Ripon Street for interior architects, retail rollouts, hospitality venues, and signage structures across Kolkata—with clean TIG/MIG welds, epoxy priming, powder coating, and site rigging.",
    summary:
      "ADG engineers and fabricates custom metal frames, staircases, partition grids, storefront portals, canopy sub-frames, and architectural metal features.",
    diagramVariant: "metal-frame",
    comparisonTitle: "Metal Alloy & Surface Finish Guide",
    comparisonHeaders: ["Metal Alloy", "Structural Strength", "Finish Options", "Primary Use Cases"],
    comparisonRows: [
      {
        specification: "Mild Steel (MS / CRCA)",
        optionA: "High load-bearing rigidity",
        optionB: "Epoxy primer + PU paint or oven-baked powder coat",
        guidance: "Primary choice for sub-frames, loft decks, table bases, and partition grids.",
      },
      {
        specification: "Stainless Steel (SS 304)",
        optionA: "High rigidity + corrosion immunity",
        optionB: "Brushed hairline, mirror #8, or PVD gold/rose/bronze",
        guidance: "Ideal for exposed exteriors, handrails, luxury retail trims, and wet zones.",
      },
      {
        specification: "Aluminium Profiles",
        optionA: "Lightweight, zero rust",
        optionB: "Anodised, PVDF, or powder-coated",
        guidance: "Ideal for suspended ceiling baffles, sign cabinets, and slim partition frames.",
      },
    ],
    aeoSections: [
      {
        question: "What is custom architectural metal fabrication?",
        answer:
          "Custom architectural metal fabrication transforms structural steel, stainless steel, and aluminium sections into made-to-measure frames, partitions, display fixtures, facade structures, and bespoke architectural elements.",
      },
      {
        question: "What applications does custom metal fabrication serve?",
        answer:
          "Applications include signage pylons and fascia steel sub-frames, glass-and-metal office partitions, retail garment/display racks, hospitality bar back-structures, staircase railings, and exterior decorative portals.",
      },
      {
        question: "What metals and finishes does ADG work with?",
        answer:
          "We fabricate in Mild Steel (MS/CRCA), Stainless Steel (SS 304 / 202 depending on indoor/outdoor duty), and structural aluminium—finished via powder coating, PU automotive paint, brushed hairline polishing, or PVD plating.",
      },
      {
        question: "What affects the cost of custom metal fabrication?",
        answer:
          "Cost is governed by alloy selection, section wall thickness (gauge), weld grinding complexity (seamless architectural joints vs structural welds), finish system (powder coat vs PVD), and site hoisting/anchoring access.",
      },
      {
        question: "What information is required for a metal fabrication quote?",
        answer:
          "Send CAD drawings or dimensioned sketches, target dimensions, weight/load expectations, indoor or outdoor exposure, preferred finish colour, and site installation location.",
      },
      {
        question: "How does ADG execute metal fabrication?",
        answer:
          "Stock is laser-cut or mitre-sawed, jig-aligned for squareness, welded cleanly, ground flush on visible corners, chemically treated/primed against rust, finished, and dry-assembled before site delivery.",
      },
      {
        question: "What affects on-site installation of metal structures?",
        answer:
          "Stairwell/elevator clearance for oversized frames (requiring bolted knock-down modular joints where needed), slab/beam anchor suitability, and fire safety during any site welding.",
      },
      {
        question: "What is the typical metal fabrication workflow?",
        answer:
          "Site clearance check -> structural shop drawing -> workshop cutting & jig welding -> surface prep & coating -> modular delivery & anchor installation.",
      },
      {
        question: "What should buyers verify before commissioning architectural metalwork?",
        answer:
          "Verify tube wall thickness in millimetres rather than generic pipe size, check weld dressing on visible corners, and confirm rust-inhibiting primer is applied before topcoats on mild steel.",
      },
    ],
    quotationChecklist: [
      "CAD drawing, reference sketch, or elevation dimensions",
      "Indoor vs outdoor location (determines SS vs MS & coating)",
      "Expected load or mounting surface details",
      "Desired surface finish (powder coat, PU, brushed SS, PVD)",
    ],
    faqs: [
      {
        question: "Can large metal frames fit into upper-floor Kolkata offices with small lifts?",
        answer:
          "Yes. We design oversized metal partitions and structures in modular bolted sections with concealed splices so they move safely through standard lifts and assemble cleanly on site.",
      },
      {
        question: "Do you supply standalone metal structures to architects and contractors?",
        answer:
          "Yes. We execute bespoke metal fabrication both as standalone architectural packages and as part of turnkey ADG interior/signage builds.",
      },
    ],
    relatedSlugs: [
      "cnc-jali-cutting-kolkata",
      "custom-furniture-fabrication",
      "acp-signage-cladding-kolkata",
    ],
  },
  {
    slug: "retail-signage-branding",
    pillar: "signage-branding",
    code: "SRV-07",
    title: "Retail Signage and Branding",
    shortTitle: "Retail Signage & Branding",
    seoTitle: "Retail Store Signage, Wayfinding & Showroom Branding in Kolkata — ADG",
    seoDescription:
      "Complete retail signage and environmental branding for showrooms, high-street stores, and mall outlets in Kolkata by AD Graphics & Company.",
    serviceType: "Retail Signage and Environmental Branding",
    localHeadline: "Cohesive storefront fascia, window graphics, and in-store brand navigation.",
    localContextNote:
      "Built for high-street retail corridors and shopping malls across Kolkata—ensuring brand consistency from street-facing fascia down to aisle wayfinding and checkout backdrops.",
    summary:
      "ADG delivers end-to-end retail branding packages combining illuminated storefronts, category wayfinding, backlit brand walls, POP fixtures, and vinyl/glass graphics.",
    diagramVariant: "retail-system",
    comparisonTitle: "Retail Touchpoint Architecture",
    comparisonHeaders: ["Store Zone", "Primary Sign / Brand Asset", "Key Engineering Factor", "Brand Impact"],
    comparisonRows: [
      {
        specification: "Storefront / Mall Bulkhead",
        optionA: "ACP fascia + 3D LED channel letters",
        optionB: "High contrast & clean mall-compliant driver access",
        guidance: "Captures footfall from 30–100 feet along busy retail corridors.",
      },
      {
        specification: "Glazing & Entry Threshold",
        optionA: "Frosted/cut vinyl, hanging blade signs, hours plaque",
        optionB: "UV-resistant adhesive films & slim acrylic blades",
        guidance: "Communicates positioning before the customer steps across the threshold.",
      },
      {
        specification: "In-Store Navigation & Cash Wrap",
        optionA: "Category header bars, backlit fabric frames, cash-wrap 3D logo",
        optionB: "Modular clip/stud mounting for seasonal campaign swaps",
        guidance: "Guides shopper flow and reinforces brand recall at checkout.",
      },
    ],
    aeoSections: [
      {
        question: "What is retail signage and environmental branding?",
        answer:
          "Retail signage and branding integrates all visual communication touchpoints across a store—exterior fascia, window displays, departmental wayfinding, promotional frames, and cash-counter branding—into one consistent physical system.",
      },
      {
        question: "What retail formats does ADG serve?",
        answer:
          "ADG works with apparel showrooms, jewellery boutiques, electronics outlets, pharmacies and optical stores, flagship brand stores, and multi-outlet retail rollouts.",
      },
      {
        question: "What materials are used in retail branding?",
        answer:
          "Combinations of cast acrylic, SS 304 trim, ACP fascia panels, extruded aluminium textile lightboxes (SEG fabric frames), powder-coated steel display headers, and architectural vinyl films.",
      },
      {
        question: "What affects retail signage rollout costs?",
        answer:
          "Cost depends on store frontage width, number of interior wayfinding/branding zones, lighting systems (3D LED vs backlit SEG fabric frames), mall fit-out night-shift rules, and multi-store repeatability.",
      },
      {
        question: "What information is required for a retail branding quotation?",
        answer:
          "Provide store layout or brand guideline manual, storefront elevation dimensions, list of interior signage zones, store location (high-street vs mall), and target opening date.",
      },
      {
        question: "How does ADG fabricate multi-element retail branding packages?",
        answer:
          "All exterior and interior elements are engineered from one master brand specification so colour temperatures, typography proportions, and metallic/paint finishes match across every sign.",
      },
      {
        question: "What affects retail signage installation?",
        answer:
          "Mall management fit-out approvals (weight limits, fire-retardant materials, concealed transformers), high-street scaffolding permits, and coordination with ceiling/lighting contractors.",
      },
      {
        question: "What is the typical retail branding workflow?",
        answer:
          "Store survey -> signage & wayfinding schedule -> brand guideline adaptation & shop drawings -> parallel workshop production -> staged night/site install -> launch-ready illumination audit.",
      },
      {
        question: "What should retail brands look for in a signage partner?",
        answer:
          "Consistent colour calibration across batches, clean hidden wiring, repeatable specification sheets for future store openings, and in-house fabrication to protect store launch deadlines.",
      },
    ],
    quotationChecklist: [
      "Store elevation plan or storefront photo with dimensions",
      "Brand guideline PDF / vector logo assets",
      "Store format (high-street shopfront or mall unit)",
      "Target store launch window",
    ],
    faqs: [
      {
        question: "Can ADG follow strict corporate or franchise brand books?",
        answer:
          "Yes. We map Pantone/RAL colours, Kelvin LED temperatures, and exact font tolerances to franchise brand manuals and provide physical sample swatches before batch production.",
      },
      {
        question: "Do you handle both the exterior shopfront sign and indoor branding counters?",
        answer:
          "Yes—combining both eliminates colour mismatches and coordinates installation ahead of store opening.",
      },
    ],
    relatedSlugs: [
      "led-signage-kolkata",
      "commercial-interior-design-execution-kolkata",
      "custom-furniture-fabrication",
    ],
  },
  {
    slug: "restaurant-hospitality-interiors",
    pillar: "spaces-interiors",
    code: "SRV-08",
    title: "Restaurant and Hospitality Interiors",
    shortTitle: "Hospitality Interiors",
    seoTitle: "Restaurant, Cafe & Hospitality Interior Execution in Kolkata — ADG",
    seoDescription:
      "Design-build restaurant interiors, bespoke bar counters, CNC decorative screens, custom banquette seating, and illuminated signage in Kolkata by ADG.",
    serviceType: "Restaurant and Hospitality Interior Execution",
    localHeadline: "Atmospheric dining spaces built for heavy daily service and unmistakable street presence.",
    localContextNote:
      "Engineered for Kolkata's cafes, fine-dining venues, bakeries, and lounges—combining durable spill-resistant finishes, acoustic warmth, custom booth furniture, and atmospheric facade signage.",
    summary:
      "ADG designs and fabricates hospitality interiors uniting front-of-house spatial character, custom bar and service counters, metal/jali partitions, seating, and signage.",
    diagramVariant: "hospitality-space",
    comparisonTitle: "Hospitality Zone Engineering",
    comparisonHeaders: ["Hospitality Zone", "Design Priority", "Material Resilience", "ADG Workshop Contribution"],
    comparisonRows: [
      {
        specification: "Facade & Entry Canopy",
        optionA: "Warm halo signage, menu boards, architectural portal",
        optionB: "Weather-sealed SS/brass finishes & warm 2700K–3000K LEDs",
        guidance: "Creates immediate evening street appeal without harsh glare.",
      },
      {
        specification: "Bar, Bakery & Service Counters",
        optionA: "Ergonomic pass-throughs, fluted front fascia, under-lighting",
        optionB: "Moisture-resistant BWR ply, steel sub-frames, stone/quartz tops",
        guidance: "Built for continuous wipe-downs, equipment weight, and heavy footfall.",
      },
      {
        specification: "Dining Partitioning & Seating",
        optionA: "Acoustic zoning, custom booths, decorative ceiling baffles",
        optionB: "High-rub-count upholstery, welded steel table frames",
        guidance: "Balances intimate table acoustics with flexible turnover layouts.",
      },
    ],
    aeoSections: [
      {
        question: "What does restaurant and hospitality interior execution cover?",
        answer:
          "It covers dining layout optimisation, feature walls and ceiling installations, custom bar/pos/display counters, banquette and loose furniture fabrication, lighting mood integration, and exterior restaurant signage.",
      },
      {
        question: "What hospitality venues does ADG build?",
        answer:
          "Cafes, specialty bakeries, casual and fine-dining restaurants, cloud-kitchen storefronts, hotel lobbies, and dessert parlours across Kolkata.",
      },
      {
        question: "What materials perform best in busy restaurants?",
        answer:
          "BWR/marine-grade plywood for wet-adjacent counters, powder-coated MS or SS 304 frames, compact laminates, quartz/granite tops, commercial-grade upholstery, fluted/CNC-routed acoustic panels, and warm architectural LEDs.",
      },
      {
        question: "What affects restaurant interior execution cost?",
        answer:
          "Seat count and carpet area, bespoke bar/kitchen pass complexity, acoustic ceiling/wall treatments, custom metal and jali feature fabrication, and existing MEP/exhaust readiness.",
      },
      {
        question: "What information is required for a hospitality interior quotation?",
        answer:
          "Share floor plan with approximate seat target, venue concept/mood references, Kolkata location, current site state (bare shell vs takeover), and whether exterior signage is included.",
      },
      {
        question: "How does ADG reduce restaurant pre-opening delays?",
        answer:
          "Banquette bases, bar front fascia, metal shelf gantries, CNC jali dividers, and exterior signage are built concurrently at our Ripon Street workshop while on-site plumbing and wiring finish.",
      },
      {
        question: "What affects hospitality fit-out installation?",
        answer:
          "Ventilation/exhaust duct clearances above ceilings, floor drainage slopes near bars and coffee stations, fire-egress aisle widths, and acoustic isolation from residential neighbours.",
      },
      {
        question: "What is the typical hospitality interior workflow?",
        answer:
          "Site & MEP survey -> dining flow & concept design -> material & furniture mockup sign-off -> workshop fabrication + site civil works -> installation, lighting focus & facade sign commissioning.",
      },
      {
        question: "What should hospitality founders consider before fit-out?",
        answer:
          "Prioritise wipeable, stain-resistant surfaces on service zones, sturdy steel-reinforced table bases that never wobble, and warm glare-free lighting rather than fragile residential materials.",
      },
    ],
    quotationChecklist: [
      "Venue floor area (sq. ft.) and target seating capacity",
      "Site status (bare shell vs existing restaurant renovation)",
      "Scope of custom furniture, bar counter, and facade signage",
      "Kolkata neighbourhood and target opening timeline",
    ],
    faqs: [
      {
        question: "Can ADG fabricate custom booths, tables, and bar gantries together?",
        answer:
          "Yes. Fabricating fixed joinery, metal ceiling gantries, and dining furniture together ensures exact finish matching and dimensions aligned to your floor plan.",
      },
      {
        question: "Do you coordinate the exterior cafe/restaurant signboard too?",
        answer:
          "Yes—including halo-lit metal letters, backlit menu displays, and ACP or timber-textured facade cladding.",
      },
    ],
    relatedSlugs: [
      "commercial-interior-design-execution-kolkata",
      "custom-furniture-fabrication",
      "cnc-jali-cutting-kolkata",
    ],
  },
  {
    slug: "office-interior-solutions",
    pillar: "spaces-interiors",
    code: "SRV-09",
    title: "Office Interior Solutions",
    shortTitle: "Office Interiors",
    seoTitle: "Commercial Office Interior Design & Execution in Kolkata — ADG",
    seoDescription:
      "Modern office interiors, glass-and-metal conference partitions, custom workstations, reception branding, and acoustic execution in Kolkata by ADG.",
    serviceType: "Commercial Office Interior Solutions",
    localHeadline: "Disciplined workplaces uniting acoustic zoning, modular joinery, and corporate identity.",
    localContextNote:
      "Engineered for offices across Salt Lake Sector V, New Town, Park Street, and Camac Street—delivering clean cable management, acoustic meeting rooms, custom desks, and branded reception lobbies.",
    summary:
      "ADG plans, fabricates, and executes commercial office interiors covering reception architecture, glass/metal cabin systems, workstations, conference tables, and corporate branding.",
    diagramVariant: "office-system",
    comparisonTitle: "Workplace Zone Engineering",
    comparisonHeaders: ["Office Zone", "Core Requirement", "Fabrication & Material System", "Operational Benefit"],
    comparisonRows: [
      {
        specification: "Reception & Brand Lobby",
        optionA: "Authoritative first impression & visitor control",
        optionB: "Fluted/stone-textured backing + 3D SS/acrylic brand mark",
        guidance: "Communicates institutional credibility the moment clients step off the lift.",
      },
      {
        specification: "Workstations & Conference Rooms",
        optionA: "Clean power/data routing & acoustic clarity",
        optionB: "Powder-coated steel underframes, grommet troughs, acoustic baffles",
        guidance: "Eliminates exposed cabling and adapts cleanly to evolving headcount.",
      },
      {
        specification: "Executive Cabins & Partitions",
        optionA: "Daylight sharing with visual privacy",
        optionB: "Slim aluminium/MS glass frames + custom frosted brand films",
        guidance: "Maintains open spatial feel while isolating call and meeting noise.",
      },
    ],
    aeoSections: [
      {
        question: "What do ADG office interior solutions include?",
        answer:
          "Our scope covers workplace layout planning, reception counters and brand walls, glass-and-metal partitions, custom workstations and boardroom tables, acoustic treatments, storage systems, and office wayfinding.",
      },
      {
        question: "What types of offices does ADG execute?",
        answer:
          "Corporate headquarters, IT and consulting floors, architectural/legal practices, medical administrative offices, showroom back-offices, and institutional workspaces.",
      },
      {
        question: "What materials are used in office build-outs?",
        answer:
          "Commercial BWR/calibrated plywood, matte anti-fingerprint laminates, acoustic PET felt, toughened acoustic glass, powder-coated CRCA steel frames, brushed stainless steel trims, and architectural linear LEDs.",
      },
      {
        question: "What affects office interior fit-out cost?",
        answer:
          "Workstation density, linear feet of acoustic glass partitioning, ceiling/HVAC modifications, custom conference table AV integration, and building shift restrictions in IT/commercial parks.",
      },
      {
        question: "What information is needed for an office interior quotation?",
        answer:
          "Provide floor plan with workstation and cabin count, carpet area (sq. ft.), building location (e.g., Sector V, New Town, Central Kolkata), and target move-in schedule.",
      },
      {
        question: "How does workshop fabrication improve office builds?",
        answer:
          "Desks, storage credenzas, partition frames, and reception counters are precision-machined at Ripon Street with concealed cable channels, leaving site teams to handle rapid assembly and finishing.",
      },
      {
        question: "What affects office interior installation?",
        answer:
          "IT park night-only noisy-work rules, freight elevator clearances for long conference tabletops, raised-floor or ceiling data/power drop alignment, and sprinkler/smoke-detector positioning.",
      },
      {
        question: "What is the typical office interior project workflow?",
        answer:
          "Brief & seat count planning -> CAD zoning & 3D key views -> BOQ & furniture shop drawings -> site MEP + parallel workshop fabrication -> assembly, glass/film install & handover.",
      },
      {
        question: "What should organisations evaluate before selecting an office fit-out partner?",
        answer:
          "Verify ergonomic desk heights and leg-frame rigidity, confirm acoustic sealing along partition junctions, inspect concealed raceway accessibility, and demand itemised hardware/board specs.",
      },
    ],
    quotationChecklist: [
      "Office floor plan or total carpet area (sq. ft.)",
      "Required workstation count, cabins, and meeting rooms",
      "Building location and fit-out rule constraints",
      "Need for corporate signage, glass frosting, and wayfinding",
    ],
    faqs: [
      {
        question: "Can you execute an office fit-out in stages while part of our team continues working?",
        answer:
          "Yes. By pre-fabricating furniture, partitions, and brand walls at our Ripon Street facility, on-site disruption is minimised and phased by zone.",
      },
      {
        question: "Do your conference tables support concealed HDMI, power, and LAN pop-up boxes?",
        answer:
          "Yes. Every boardroom table is detailed in CAD around exact power/AV box cutouts and hollow cable-routing legs.",
      },
    ],
    relatedSlugs: [
      "commercial-interior-design-execution-kolkata",
      "custom-furniture-fabrication",
      "3d-letter-signage-kolkata",
    ],
  },
  {
    slug: "custom-furniture-fabrication",
    pillar: "fabrication-engineering",
    code: "SRV-10",
    title: "Custom Furniture and Fabrication",
    shortTitle: "Custom Furniture",
    seoTitle: "Custom Commercial Furniture & Bespoke Joinery Fabrication in Kolkata — ADG",
    seoDescription:
      "Bespoke reception desks, retail display fixtures, conference tables, restaurant seating, and steel-and-timber commercial furniture fabricated in Kolkata by ADG.",
    serviceType: "Custom Commercial Furniture and Millwork Fabrication",
    localHeadline: "Made-to-measure commercial furniture fusing calibrated joinery and welded metalwork.",
    localContextNote:
      "Fabricated in-house at 8A, Ripon Street when catalogue furniture fails on dimension, durability, or architectural integration—built to exact room spans, cable routing, and heavy commercial use.",
    summary:
      "ADG engineers and manufactures bespoke commercial furniture—reception counters, boardroom tables, retail islands, display gondolas, and hospitality booths.",
    diagramVariant: "custom-furniture",
    comparisonTitle: "Bespoke Workshop Build vs Off-the-Shelf Catalogue",
    comparisonHeaders: ["Criteria", "Catalogue Furniture", "ADG Custom Fabrication", "Commercial Advantage"],
    comparisonRows: [
      {
        specification: "Dimensional Fit",
        optionA: "Fixed standard sizes leaving awkward wall gaps",
        optionB: "Built to exact site millimetre clearances",
        guidance: "Maximises usable floor area in compact Kolkata retail and office spaces.",
      },
      {
        specification: "Structural Sub-Frame",
        optionA: "Particleboard cam-locks prone to loosening",
        optionB: "Welded steel frames + calibrated BWR/HDHMR + heavy hardware",
        guidance: "Built for multi-year daily commercial wear and relocation.",
      },
      {
        specification: "Service & Brand Integration",
        optionA: "External wires and generic finishes",
        optionB: "Concealed LED channels, cable troughs & brand-matched finishes",
        guidance: "Turns reception desks and retail islands into focal architectural pieces.",
      },
    ],
    aeoSections: [
      {
        question: "What is custom commercial furniture fabrication?",
        answer:
          "Custom commercial furniture fabrication designs and manufactures site-specific tables, counters, display systems, seating, and storage built around exact spatial dimensions, structural loads, and architectural finishes.",
      },
      {
        question: "What pieces does ADG fabricate?",
        answer:
          "Reception desks, retail merchandise gondolas, cash-wrap counters, restaurant dining tables and booths, bar stations, boardroom conference tables, modular workstations, and architectural credenzas.",
      },
      {
        question: "What materials are used in ADG custom furniture?",
        answer:
          "Calibrated BWR/marine plywood, HDHMR, solid hardwood trims, natural veneers, compact/high-pressure laminates, PU matte/gloss spray finishes, stone/solid-surface tops, powder-coated steel, and brushed SS inlays.",
      },
      {
        question: "What affects the cost of custom furniture fabrication?",
        answer:
          "Piece dimensions, core board grade, welded steel substructure complexity, finish type (laminate vs veneer/PU/stone), soft-close/heavy-duty hardware, integrated LED lighting, and batch quantity.",
      },
      {
        question: "What information is required for a custom furniture quotation?",
        answer:
          "Share reference images or architect drawings, overall length/width/height, quantity, expected daily usage/load, preferred top and base materials, and delivery location.",
      },
      {
        question: "How does custom furniture fabrication work at ADG?",
        answer:
          "CAD shop drawings define board thicknesses, steel frame sections, and hardware clearances; steel bases are welded and powder-coated; CNC-cut joinery is edge-banded or PU-finished; and assemblies undergo full mock fit-up before dispatch.",
      },
      {
        question: "What affects delivery and installation of custom furniture?",
        answer:
          "Doorway, staircase, and lift dimensions at the site—long reception desks and conference tables are engineered with concealed knockdown joints for safe building entry and levelled on adjustable glides.",
      },
      {
        question: "What is the typical custom furniture workflow?",
        answer:
          "Site access & size check -> shop drawing & finish swatch approval -> parallel metal + woodwork fabrication -> workshop inspection -> site placement, levelling & power hookup.",
      },
      {
        question: "What should buyers verify when commissioning custom furniture?",
        answer:
          "Specify core board grade (BWR/calibrated ply or HDHMR rather than unsealed particleboard), check edge-banding/PU sealing against humidity, and verify hardware load ratings on drawers and hinges.",
      },
    ],
    quotationChecklist: [
      "Piece dimensions (L x W x H) and unit quantity",
      "Reference sketch, photo, or CAD elevation",
      "Finish preference (laminate, veneer, PU, metal, stone top)",
      "Integrated lighting or power/AV cutout needs",
    ],
    faqs: [
      {
        question: "Can you fabricate a single statement reception counter or batch retail fixtures?",
        answer:
          "Yes. Our Ripon Street workshop handles both one-off statement reception desks and repeatable multi-unit retail or restaurant furniture batches.",
      },
      {
        question: "How do you protect custom wood furniture against Kolkata monsoon humidity?",
        answer:
          "We use BWR-grade cores or high-density moisture-resistant boards, seal underside and concealed edges, and elevate timber bases on metal plinths or adjustable glides.",
      },
    ],
    relatedSlugs: [
      "commercial-interior-design-execution-kolkata",
      "custom-metal-fabrication",
      "office-interior-solutions",
    ],
  },
] as const;

export function getServiceBySlug(slug: string): ServiceDefinition | undefined {
  return PRIORITY_SERVICES.find((service) => service.slug === slug);
}

export function getServicesByPillar(pillar: PillarId): readonly ServiceDefinition[] {
  return PRIORITY_SERVICES.filter((service) => service.pillar === pillar);
}
