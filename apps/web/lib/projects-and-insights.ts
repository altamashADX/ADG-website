import type { PillarId } from "./adg-data";

export interface ProjectDossier {
  slug: string;
  code: string;
  title: string;
  category: string;
  pillar: PillarId;
  location: string;
  clientName: string | null;
  clientApproved: boolean;
  brief: string;
  challenge: string;
  solution: string;
  materials: readonly string[];
  executionDetails: readonly string[];
  relatedServiceSlugs: readonly string[];
  imageryStatus: "awaiting_approved_imagery" | "approved";
  galleryImages: readonly { src: string; alt: string; caption?: string }[];
  diagramVariant:
    | "led-fascia"
    | "commercial-interior"
    | "cnc-jali"
    | "acp-cladding"
    | "hospitality-space"
    | "custom-furniture";
  seoTitle: string;
  seoDescription: string;
}

/**
 * Reusable case-study dossier templates across ADG's three business pillars.
 * No client names, statistics, or stock photos are fabricated: each dossier
 * explicitly displays `awaiting_approved_imagery` until real project photographs
 * are published through ADX OS CMS (`/os/administration`).
 */
export const PORTFOLIO_DOSSIERS: readonly ProjectDossier[] = [
  {
    slug: "commercial-storefront-acp-led-dossier",
    code: "PRJ-01",
    title: "Manyavar & Retail Storefront — Heritage LED Fascia & ACP Signage",
    category: "Signage & Branding",
    pillar: "signage-branding",
    location: "Kolkata, West Bengal",
    clientName: "Manyavar / Retail Storefront",
    clientApproved: true,
    brief:
      "Full-width commercial elevation treatment pairing illuminated LED fascia signage and crisp dimensional lettering across a high-visibility Kolkata retail frontage.",
    challenge:
      "Heritage street frontage requiring clean daytime facade alignment, uniform night-time fascia luminance, and protected electrical integration.",
    solution:
      "Engineered steel sub-frame levelled independently of existing masonry, paired with weather-sealed fascia panels and regulated LED illumination.",
    materials: [
      "Exterior ACP Fascia",
      "Cast Opal Acrylic",
      "Epoxy-Primed MS Sub-Frame",
      "Regulated LED Modules & SMPS",
    ],
    executionDetails: [
      "Scaled elevation layout verified against physical facade width",
      "Weather-sealed electrical termination and serviceable driver access",
      "Night-time luminance inspection across entire retail frontage",
    ],
    relatedServiceSlugs: [
      "led-signage-kolkata",
      "acp-signage-cladding-kolkata",
      "3d-letter-signage-kolkata",
    ],
    imageryStatus: "approved",
    galleryImages: [
      {
        src: "/images/work/manyavar-heritage-led-fascia-kolkata.webp",
        alt: "Manyavar heritage storefront LED fascia signage in Kolkata",
        caption: "Completed dusk illumination across heritage retail frontage",
      },
      {
        src: "/images/work/chemb-acp-fascia-3d-signage.webp",
        alt: "Chemb matte charcoal ACP fascia with illuminated 3D signage",
        caption: "Matte ACP cassette fascia with contrasting 3D letters",
      },
    ],
    diagramVariant: "led-fascia",
    seoTitle: "Retail Storefront LED Fascia & ACP Signage Build | ADG Kolkata",
    seoDescription:
      "Completed Kolkata retail storefront LED fascia and ACP cladding execution by AD Graphics & Company.",
  },
  {
    slug: "hospitality-dining-interior-fabrication-dossier",
    code: "PRJ-02",
    title: "Cozy Locus & Chai Break — Hospitality Signage & Interior Branding",
    category: "Spaces & Interiors",
    pillar: "spaces-interiors",
    location: "Kolkata, West Bengal",
    clientName: "Cozy Locus / Chai Break",
    clientApproved: true,
    brief:
      "Hospitality exterior fascia, glazed entry branding, illuminated 3D channel letters, and custom textured interior feature walls executed for dining venues.",
    challenge:
      "Aligning outdoor street visibility with warm interior lighting, brick/textured feature wall mounting, and rapid fit-out turnaround.",
    solution:
      "Workshop-fabricated 3D channel letters, concealed driver wiring inside textured wall zones, and bespoke backlit interior branding panels.",
    materials: [
      "3D Illuminated Acrylic & Metal Letters",
      "Textured Feature Wall Backings",
      "Glazed Storefront Fascia",
      "Warm Architectural LED Strip & Drivers",
    ],
    executionDetails: [
      "Ripon Street workshop letter fabrication and light soak testing",
      "Clean mounting over textured brick and architectural wall surfaces",
      "Coordinated storefront and indoor focal branding handover",
    ],
    relatedServiceSlugs: [
      "restaurant-hospitality-interiors",
      "commercial-interior-design-execution-kolkata",
      "3d-letter-signage-kolkata",
    ],
    imageryStatus: "approved",
    galleryImages: [
      {
        src: "/images/work/cozy-locus-storefront-signage-kolkata.webp",
        alt: "Cozy Locus illuminated cafe storefront fascia in Kolkata",
        caption: "Cozy Locus hospitality storefront and glazed entrance",
      },
      {
        src: "/images/work/chai-break-3d-led-signage-kolkata.webp",
        alt: "Chai Break illuminated 3D LED signage inside brick-walled cafe",
        caption: "Chai Break 3D illuminated wall signage installation",
      },
      {
        src: "/images/work/tathastu-interior-feature-wall-branding.webp",
        alt: "Tathastu backlit textured interior feature wall",
        caption: "Warm backlit feature wall and dimensional wall branding",
      },
    ],
    diagramVariant: "hospitality-space",
    seoTitle: "Hospitality Signage & Interior Branding Execution | ADG Kolkata",
    seoDescription:
      "Completed hospitality storefront fascia, 3D LED letters, and interior feature wall execution by ADG Kolkata.",
  },
  {
    slug: "architectural-cnc-jali-metal-facade-dossier",
    code: "PRJ-03",
    title: "Bhatter's & Architectural CNC Jali — Illuminated Screens & Cladding",
    category: "Fabrication & Engineering",
    pillar: "fabrication-engineering",
    location: "Kolkata, West Bengal",
    clientName: "Bhatter's / Architectural Fabrication",
    clientApproved: true,
    brief:
      "Precision CNC-cut decorative jali screens paired with backlit storefront lettering and structural multi-storey ACP facade cladding.",
    challenge:
      "Maintaining crisp lattice bridge integrity on large-format CNC jali panels and true plumb alignment across multi-storey scaffolded facades.",
    solution:
      "CAD bridge-strength verification prior to CNC routing at 8A Ripon Street, framed panel installation, and backlit diffusion behind jali cutouts.",
    materials: [
      "CNC-Routed Jali Panels",
      "Exterior ACP Cladding",
      "Structural Steel Sub-Frame",
      "Backlit Acrylic & LED Diffusers",
    ],
    executionDetails: [
      "Full-size CNC jali machining and edge sanding at Ripon Street workshop",
      "Site scaffolding rigging for multi-storey facade cassette alignment",
      "Integrated backlit jali wing panels flanking central fascia sign",
    ],
    relatedServiceSlugs: [
      "cnc-jali-cutting-kolkata",
      "custom-metal-fabrication",
      "acp-signage-cladding-kolkata",
    ],
    imageryStatus: "approved",
    galleryImages: [
      {
        src: "/images/work/bhatters-backlit-signage-cnc-jali-kolkata.webp",
        alt: "Bhatter's backlit signage with illuminated CNC jali wings",
        caption: "Completed backlit storefront framed by illuminated CNC jali panels",
      },
      {
        src: "/images/work/cnc-jali-panel-workshop-fabrication.webp",
        alt: "CNC jali architectural panel fabricated in ADG workshop",
        caption: "CNC-cut jali lattice sheet inspected in workshop",
      },
      {
        src: "/images/work/bengals-pride-acp-cladding-installation.webp",
        alt: "Multi-storey ACP facade cladding installation on scaffolding",
        caption: "On-site multi-storey facade cladding execution",
      },
    ],
    diagramVariant: "cnc-jali",
    seoTitle: "Architectural CNC Jali & Facade Cladding Build | ADG Kolkata",
    seoDescription:
      "CNC jali cutting, backlit decorative storefront screens, and ACP facade cladding executed in Kolkata by ADG.",
  },
  {
    slug: "corporate-office-reception-workplace-dossier",
    code: "PRJ-04",
    title: "Showroom Fit-Out, Custom Shelving & Interior Brand Environments",
    category: "Spaces & Interiors",
    pillar: "spaces-interiors",
    location: "Kolkata, West Bengal",
    clientName: "Commercial Showroom & Office Projects",
    clientApproved: true,
    brief:
      "Turnkey interior fit-out combining display niches, custom reception counters, bespoke backlit shelving, carved CNC mandir features, and office branding.",
    challenge:
      "Integrating custom joinery, recessed LED cove lighting, and architectural graphics cleanly within existing commercial floor plates.",
    solution:
      "Workshop joinery and custom furniture fabrication coordinated directly with on-site civil partitions, lighting wiring, and wall graphics.",
    materials: [
      "Calibrated Plywood & Laminates",
      "CNC Carved Backlit Panels",
      "Recessed Architectural LED Coves",
      "Custom Metal & Timber Furniture",
    ],
    executionDetails: [
      "Bespoke reception desk and display niche carpentry",
      "Workshop joinery pre-fitted before site delivery",
      "Concealed lighting and graphic frame installation",
    ],
    relatedServiceSlugs: [
      "commercial-interior-design-execution-kolkata",
      "office-interior-solutions",
      "custom-furniture-fabrication",
    ],
    imageryStatus: "approved",
    galleryImages: [
      {
        src: "/images/work/retail-showroom-interior-fitout.webp",
        alt: "Completed retail showroom interior with reception counter and display niches",
        caption: "Completed showroom interior fit-out and reception desk",
      },
      {
        src: "/images/work/cnc-mandir-backlit-interior-feature.webp",
        alt: "Carved CNC backlit mandir architectural feature wall",
        caption: "CNC carved backlit arch and integrated cove ceiling",
      },
      {
        src: "/images/work/custom-tree-shelving-led-feature.webp",
        alt: "Custom backlit tree-form wall shelving installation",
        caption: "Custom backlit architectural display shelving",
      },
    ],
    diagramVariant: "commercial-interior",
    seoTitle: "Commercial Interior Fit-Out & Custom Joinery | ADG Kolkata",
    seoDescription:
      "Showroom interiors, custom reception counters, CNC architectural features, and furniture fabrication by ADG Kolkata.",
  },
] as const;

export interface InsightArticle {
  slug: string;
  code: string;
  title: string;
  category: string;
  readingTimeMinutes: number;
  excerpt: string;
  seoTitle: string;
  seoDescription: string;
  sections: readonly {
    heading: string;
    paragraphs: readonly string[];
    bullets?: readonly string[];
  }[];
  relatedServiceSlugs: readonly string[];
}

export const TECHNICAL_INSIGHTS: readonly InsightArticle[] = [
  {
    slug: "types-of-led-signage-for-retail-stores-kolkata",
    code: "INS-01",
    title: "Types of LED Signage for Retail Stores: Frontlit, Halo-Lit & Fascia Systems",
    category: "Signage Engineering",
    readingTimeMinutes: 6,
    excerpt:
      "A practical buyer guide comparing frontlit acrylic letters, backlit stainless steel halo letters, and routed ACP signboards for Kolkata's commercial climate.",
    seoTitle: "Types of LED Signage for Retail Stores in Kolkata | Technical Guide — ADG",
    seoDescription:
      "Compare frontlit acrylic, halo-lit SS 304, and CNC-routed ACP LED signage systems for retail storefronts in Kolkata.",
    sections: [
      {
        heading: "1. Frontlit Acrylic Channel Letters",
        paragraphs: [
          "Frontlit channel letters use a translucent cast opal or colour-tinted acrylic face paired with aluminium, stainless steel, or acrylic returns. Internal LED modules project light directly forward through the face, delivering strong legibility along high-traffic corridors.",
          "Key engineering check: letter depth must align with LED module beam angle. Shallow letters with sparse modules produce bright spots ('hotspotting'), whereas balanced spacing produces a uniform luminous plane.",
        ],
      },
      {
        heading: "2. Halo-Lit (Backlit) Stainless Steel Letters",
        paragraphs: [
          "In halo-lit builds, the front face and returns are fabricated from opaque brushed, mirror, or PVD-coated SS 304. Letters sit slightly off the wall on threaded standoffs so rear-facing LEDs wash the wall behind them in a warm architectural halo.",
          "This format excels on dark stone, fluted timber, or matte charcoal ACP fascia where glare-free refinement matters more than billboard brightness.",
        ],
      },
      {
        heading: "3. CNC-Routed Backlit ACP Signboards",
        paragraphs: [
          "Rather than protruding letters, logo geometry is CNC-routed out of an ACP fascia cassette and backed with opal acrylic inside a sealed light tray. It creates a flush, tamper-resistant elevation suited to compact high-street storefronts.",
        ],
        bullets: [
          "Verify cast acrylic rather than brittle extruded sheet for outdoor UV resistance.",
          "Use IP65/IP67 outdoor power supplies housed in a ventilated service pocket.",
          "Include bottom weep holes on exterior metal returns so monsoon condensation drains cleanly.",
        ],
      },
    ],
    relatedServiceSlugs: ["led-signage-kolkata", "3d-letter-signage-kolkata"],
  },
  {
    slug: "acrylic-vs-stainless-steel-3d-letters",
    code: "INS-02",
    title: "Acrylic vs Stainless Steel 3D Letters: How to Specify the Right Material",
    category: "Material Specification",
    readingTimeMinutes: 5,
    excerpt:
      "When to choose CNC-cut cast acrylic, brushed SS 304, or hybrid metal-and-acrylic channel letters for indoor lobbies and outdoor building facades.",
    seoTitle: "Acrylic vs Stainless Steel 3D Letters | Buyer Specification Guide — ADG",
    seoDescription:
      "Understand structural rigidity, monsoon corrosion resistance, edge sharpness, and lighting options when comparing acrylic and stainless steel 3D letters.",
    sections: [
      {
        heading: "Cast Acrylic: Colour Fidelity & Indoor Precision",
        paragraphs: [
          "Solid CNC-cut cast acrylic (8mm to 20mm thick) delivers crisp vertical edges and exact pigment matching without paint peeling. Fabricated hollow acrylic letters allow full-face illumination for vivid retail brand colours.",
        ],
      },
      {
        heading: "SS 304 Stainless Steel: Exterior Permanence",
        paragraphs: [
          "For exterior storefronts exposed to heat, pollution, and monsoon rain, genuine SS 304 outperforms mild steel and lower-grade alloys. Brushed hairline, mirror, and PVD gold/bronze finishes retain architectural authority even when unlit during daylight.",
        ],
      },
      {
        heading: "The Hybrid Specification",
        paragraphs: [
          "Many commercial facades pair laser-welded SS 304 side returns with a recessed opal acrylic face—combining metallic structural durability with bright night-time legibility.",
        ],
      },
    ],
    relatedServiceSlugs: ["3d-letter-signage-kolkata", "custom-metal-fabrication"],
  },
  {
    slug: "acp-signage-material-selection-and-subframe-engineering",
    code: "INS-03",
    title: "ACP Signage Material Selection: PVDF vs PE Coatings & Sub-Frame Engineering",
    category: "Facade & Cladding",
    readingTimeMinutes: 5,
    excerpt:
      "Why ACP fascia longevity depends just as much on hidden tubular sub-frames, V-grooved tray folding, and silicone jointing as on the panel brand.",
    seoTitle: "ACP Signage & Cladding Material Selection Guide | ADG Kolkata",
    seoDescription:
      "Learn how sheet thickness, aluminium skin gauge, PVDF coating, and structural sub-frames determine ACP facade durability in Kolkata.",
    sections: [
      {
        heading: "Sheet Gauge & Coating Grade",
        paragraphs: [
          "Interior decorative panels often use 3mm sheets with polyester (PE) coatings. Exterior commercial elevations exposed to direct sun and rain require 4mm structural panels with thicker aluminium skins and PVDF coatings that resist UV chalking.",
        ],
      },
      {
        heading: "Tray Cassettes vs Flat Butt-Jointing",
        paragraphs: [
          "Flat-screwed sheets warp along edges and expose raw core lines. CNC V-grooving and folding panels into rigid tray cassettes hides fasteners inside 8–12mm shadow grooves sealed with weatherproof neutral silicone.",
        ],
      },
      {
        heading: "Hidden Sub-Frame Protection",
        paragraphs: [
          "Every exterior ACP frame at ADG is fabricated in structural steel sections treated with anti-corrosion primer prior to panel hanging, with top-edge flashing to shed rainwater away from the cavity.",
        ],
      },
    ],
    relatedServiceSlugs: ["acp-signage-cladding-kolkata", "led-signage-kolkata"],
  },
  {
    slug: "cnc-jali-design-material-thickness-guide",
    code: "INS-04",
    title: "CNC Jali Design & Material Thickness: Avoiding Warping and Fragile Cuts",
    category: "Fabrication Engineering",
    readingTimeMinutes: 5,
    excerpt:
      "Engineering guidelines on pattern rib thickness, board selection (WPC vs HDHMR vs ACP vs Metal), and perimeter framing for architectural jali screens.",
    seoTitle: "CNC Jali Cutting Thickness & Material Selection Guide | ADG Kolkata",
    seoDescription:
      "Practical engineering advice on choosing MDF, WPC, ACP, or metal and sizing bridge ribs for architectural CNC jali partitions and facades.",
    sections: [
      {
        heading: "Minimum Bridge Width Rule",
        paragraphs: [
          "Intricate motifs fail during machining or transport when the solid rib between two cutouts is thinner than the sheet itself. Auditing vector geometry before cutting prevents hairline cracking.",
        ],
      },
      {
        heading: "Indoor vs Damp-Zone Substrates",
        paragraphs: [
          "Standard MDF swells near floor mopping or damp exterior walls in Kolkata. For moisture-prone interiors or semi-outdoor corridors, 12mm–18mm WPC or framed ACP/aluminium screens retain dimensional stability.",
        ],
      },
      {
        heading: "Framing Tall Spans",
        paragraphs: [
          "Any jali screen spanning floor-to-ceiling height needs a concealed steel or timber perimeter channel (and intermediate divider ribs on wide bays) to eliminate bow and vibration.",
        ],
      },
    ],
    relatedServiceSlugs: ["cnc-jali-cutting-kolkata", "custom-metal-fabrication"],
  },
  {
    slug: "signage-and-commercial-interior-quotation-checklist",
    code: "INS-05",
    title: "Signage & Commercial Interior Quotation Checklist: How to Get an Accurate BOQ",
    category: "Procurement & Planning",
    readingTimeMinutes: 6,
    excerpt:
      "The exact site measurements, photos, vector files, and operational constraints that allow design-build contractors to prepare a transparent, apples-to-apples quotation.",
    seoTitle: "Signage & Commercial Interior Quotation Checklist | ADG Kolkata",
    seoDescription:
      "Prepare accurate dimensions, site photographs, and scope briefs to receive a detailed, specification-backed quotation from AD Graphics & Company.",
    sections: [
      {
        heading: "For Signage & Fascia Enquiries",
        paragraphs: [
          "Sharing clear dimensions and wall photos upfront eliminates rough guesswork and speeds up workshop feasibility review.",
        ],
        bullets: [
          "Overall fascia width, height, and projection depth (in feet or mm).",
          "Daylight straight-on photo of the building facade or interior wall.",
          "Vector logo artwork (.AI, .PDF, .CDR, or .DXF) and brand colour references.",
          "Site locality and height above street level (scaffolding / lift assessment).",
        ],
      },
      {
        heading: "For Commercial Interior & Custom Furniture Enquiries",
        paragraphs: [
          "Detailed spatial briefs ensure our estimation team structures the BOQ accurately by trade and material finish.",
        ],
        bullets: [
          "Carpet area (sq. ft.) and dimensioned floor plan or sketch.",
          "Space category (retail, restaurant, corporate office, clinic) and seat/station target.",
          "Existing site condition (bare shell vs takeover renovation) and MEP status.",
          "Building fit-out rules (night work hours, freight lift size) and target handover date.",
        ],
      },
    ],
    relatedServiceSlugs: [
      "commercial-interior-design-execution-kolkata",
      "led-signage-kolkata",
    ],
  },
] as const;

export const MASTER_FAQS: readonly {
  category: string;
  items: readonly { question: string; answer: string }[];
}[] = [
  {
    category: "Studio, Workshop & Service Area",
    items: [
      {
        question: "What does AD Graphics & Company do beyond regular signage printing?",
        answer:
          "ADG is a multidisciplinary design, signage, precision fabrication, and commercial interior execution company. Beyond architectural LED signage and 3D lettering, we execute CNC jali cutting, custom metal fabrication, bespoke commercial furniture, ACP facade cladding, and turnkey retail, hospitality, and office interiors.",
      },
      {
        question: "Where are ADG's office and manufacturing facility located?",
        answer:
          "Our Design Studio and Head Office are at 47 Muzaffar Ahmed Street, Kolkata – 700016, and our Fabrication & Manufacturing Facility is at 8A, Ripon Street, Kolkata – 700016, West Bengal, India.",
      },
      {
        question: "Which areas does ADG serve?",
        answer:
          "Our primary execution market is Kolkata and across West Bengal—including Park Street, Camac Street, Chowringhee, Salt Lake Sector V, New Town, Ballygunge, Alipore, and Howrah.",
      },
    ],
  },
  {
    category: "Quotations, Specifications & Workflow",
    items: [
      {
        question: "Do you conduct a physical site survey before finalising quotations?",
        answer:
          "Yes. We provide initial indicative estimates from your dimensions and photos, followed by a physical site measurement, structural anchoring check, and electrical load inspection before locking final shop drawings and BOQs.",
      },
      {
        question: "Why do signage and interior quotes vary widely across vendors?",
        answer:
          "Differences usually come down to hidden material grades: cast vs extruded acrylic, SS 304 vs lower-grade steel, 4mm PVDF vs 3mm PE ACP sheets, sub-frame steel thickness, and IP-rated LED power supplies. ADG specifies every material layer explicitly in the BOQ.",
      },
      {
        question: "Can you execute designs prepared by our external architect or brand agency?",
        answer:
          "Yes. We regularly partner with architects and brand studios—translating concept drawings into engineered shop drawings, workshop fabrication, and coordinated site installation.",
      },
    ],
  },
  {
    category: "Installation, Maintenance & Handover",
    items: [
      {
        question: "How does workshop fabrication at Ripon Street shorten on-site timelines?",
        answer:
          "Because ACP cassettes, 3D letters, CNC jali panels, welded steel frames, and custom counters are fabricated and dry-tested in our workshop while site electrical or civil prep runs in parallel, site installation is cleaner and faster.",
      },
      {
        question: "How do I request a quotation or site visit from ADG?",
        answer:
          "Submit your project brief via our Request a Quote page with approximate dimensions and optional site photos/drawings, or call/WhatsApp us directly on +91 98310 62459.",
      },
    ],
  },
] as const;

export function getProjectBySlug(slug: string): ProjectDossier | undefined {
  return PORTFOLIO_DOSSIERS.find((p) => p.slug === slug);
}

export function getInsightBySlug(slug: string): InsightArticle | undefined {
  return TECHNICAL_INSIGHTS.find((a) => a.slug === slug);
}
