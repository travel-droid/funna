<?php
/**
 * Template Name: Advertising Policy & CPP Methodology
 * Description: Comprehensive Advertiser Disclosure, Editorial Independence Charter, and Cents-Per-Point (CPP) Valuation Methodology.
 */
get_header();

$hyatt_rules = function_exists('funna_get_hyatt_transfer_rules')
    ? funna_get_hyatt_transfer_rules()
    : array('is_post_2027' => false, 'bilt_ratio' => '1:1 through Dec 31, 2026 (4:3 starting Jan 1, 2027)');

$sections = array(
    array(
        'id'    => 'editorial-independence-and-compensation',
        'icon'  => 'badge-check',
        'title' => 'Editorial Independence & Affiliate Compensation',
        'html'  => '<p>Fun-na Travel exists to help families and explorers turn everyday credit card spend, hotel loyalty perks, and smart cash bookings into unforgettable trips—without hidden math or padded rankings. To keep every destination guide, interactive calculator, and reverse-search tool 100% free without paywalls, Fun-na participates in select referral and affiliate programs:</p>
        <ul class="list-disc pl-5 space-y-2 text-sm">
            <li><strong>Credit Card Referral &amp; Affiliate Links:</strong> When you apply and are approved for a credit card through links on our site (including personal or partner referral links on <code>referyourchasecard.com</code>, <code>americanexpress.com</code>, <code>bilt.com</code>, and issuer application pages), we may earn points or financial compensation.</li>
            <li><strong>Hotel &amp; Experience Booking Partners:</strong> When you check cash hotel rates or book tours and tickets via our <strong>Stay22</strong> deep links—which connect to <strong>Booking.com</strong>, <strong>Expedia</strong>, <strong>Viator</strong>, and <strong>GetYourGuide</strong>—we may earn a commission at zero extra cost to you.</li>
            <li><strong>Curated Travel Gear (Amazon Associates):</strong> When we recommend trip-tested packing essentials, we may link to Amazon. <em>As an Amazon Associate, Fun-na Travel earns from qualifying purchases.</em></li>
        </ul>
        <div class="bg-funna-cream rounded-xl border border-funna-navy/15 p-4 mt-2">
            <p class="text-xs md:text-sm font-bold text-funna-navy leading-relaxed">
                <strong class="text-funna-red uppercase tracking-wider">Strict Editorial Firewall:</strong> No bank, credit card issuer, airline, hotel chain, or booking platform ever reviews, approves, edits, or dictates our Cents-Per-Point rankings, destination sweet spots, or card pros &amp; tradeoffs prior to or after publication. We do not cover every financial product or hotel on the market, and compensation may influence where certain card offers appear, never how our CPP math is calculated.
            </p>
        </div>',
    ),
    array(
        'id'    => 'cpp-valuation-methodology',
        'icon'  => 'calculator',
        'title' => 'Our Cents-Per-Point (CPP) Valuation Formula',
        'html'  => '<p>Every points-bookable hotel ranked <code>#1–#N</code> on Fun-na destination pages, property calculators, Points Finder, and Side-by-Side Compare is evaluated using one transparent, deterministic Cents-Per-Point formula:</p>
        <div class="bg-funna-navy text-white rounded-2xl p-5 my-3 border border-white/10 shadow-sm space-y-2">
            <span class="block text-[10px] font-black uppercase tracking-[0.2em] text-funna-teal">Official Fun-na CPP Formula</span>
            <code class="block font-mono text-xs sm:text-sm font-black text-white bg-white/10 rounded-xl p-3.5 border border-white/15 overflow-x-auto">CPP = ((Nightly Cash Rate + Applicable Cash Resort Fees Waived on Award Stays) / Nightly Points Cost) * 100</code>
            <p class="text-xs text-white/80 leading-relaxed pt-1">
                <strong>Worked Example:</strong> If a Category 7 World of Hyatt resort averages <strong>$640/night</strong> in cash plus a <strong>$50/night</strong> mandatory resort fee that Hyatt waives on award nights ($690 total avoided cash), and requires <strong>30,000 points/night</strong>, its real redemption value is <code>(($640 + $50) / 30,000) * 100 = 2.30¢/pt</code>.
            </p>
        </div>
        <ul class="list-disc pl-5 space-y-2 text-sm">
            <li><strong>Off-Peak vs. Standard vs. Peak Bands:</strong> Because both cash rates (<code>cash_rate_low</code>–<code>cash_rate_high</code>) and award charts (<code>points_cost_low</code>–<code>points_cost_high</code>) fluctuate seasonally, our destination rankings use the midpoint of each property&rsquo;s verified standard range, while our single-stay <em>Points-to-Reality Calculator</em> lets you toggle directly between <strong>Off-Peak</strong>, <strong>Standard</strong>, and <strong>Peak</strong> tiers.</li>
            <li><strong>Honest Resort-Fee Accounting:</strong> Mandatory resort or destination fees are added to avoided cash <em>only</em> when the loyalty program waives them on award stays (<code>waives_resort_fees_on_award = TRUE</code>, such as <strong>World of Hyatt</strong> and <strong>Hilton Honors</strong>). Programs that still collect resort fees on points bookings (such as <strong>Marriott Bonvoy</strong>) receive zero resort-fee inflation in their CPP score.</li>
        </ul>',
    ),
    array(
        'id'    => 'independent-hotel-guardrail',
        'icon'  => 'building-2',
        'title' => 'Why Boutique & Independent Hotels Carry Zero Points Badges',
        'html'  => '<p>Many iconic properties—such as <em>Post Ranch Inn</em> in Big Sur, <em>One&amp;Only Palmilla</em> in Los Cabos, or independent design hotels—do not belong to a transferable hotel loyalty chain. Unlike sites that slap misleading bank-point badges onto cash-only resorts, Fun-na enforces a strict database guardrail:</p>
        <ul class="list-disc pl-5 space-y-1.5 text-sm">
            <li>Non-chain hotels are classified as <code>independent-cash</code> and labeled <strong>Boutique / Cash &amp; Portal Stay</strong> with zero fabricated point costs and zero transferable-point pills.</li>
            <li>On destination guides, curated independent stays appear cleanly <em>after</em> ranked <code>#1–#N</code> loyalty-chain points properties so you can compare true award sweet spots first, then evaluate cash or credit-card travel portal options (such as Amex Fine Hotels + Resorts&reg;, Chase Travel&#8480;, or Capital One Travel).</li>
        </ul>',
    ),
    array(
        'id'    => 'deterministic-transfer-ratios',
        'icon'  => 'arrow-left-right',
        'title' => 'Deterministic Transfer Ratios & Late-2026 / 2027 Rules',
        'html'  => '<p>A hotel point is only as valuable as the bank points required to unlock it. Our Points Finder, Transfer Partners Matrix, and route guides enforce verified, date-aware bank-to-partner rules:</p>
        <ul class="list-disc pl-5 space-y-2 text-sm">
            <li><strong>World of Hyatt Transfer Tiers:</strong> <strong>Chase Sapphire Reserve&reg;</strong> transfers at a full <code>1:1</code> ratio to World of Hyatt, while <strong>Chase Sapphire Preferred&reg;</strong> transfers at <code>4:3</code> (1,000 Ultimate Rewards = 750 Hyatt points, effective October 1, 2026).</li>
            <li><strong>Bilt Rewards &rarr; World of Hyatt Transition:</strong> Bilt Rewards transfers <code>1:1</code> to World of Hyatt through <strong>December 31, 2026</strong>, and transitions to <code>4:3</code> starting <strong>January 1, 2027</strong> (current live status: <code>' . esc_html($hyatt_rules['bilt_ratio']) . '</code>). Our calculators automatically adjust required Bilt point math by +33.3% on January 1, 2027.</li>
            <li><strong>Atmos Rewards &amp; Strict Airline Truth Table:</strong> Following American Express ending Hawaiian Airlines transfers in June 2025 and the merger of Alaska Airlines + Hawaiian Airlines into <strong>Atmos Rewards</strong>, we tag Alaska/Hawaiian routes strictly with <strong>Bilt Rewards (1:1)</strong> (plus oneworld/Avios partner notes). Similarly, <strong>Delta Air Lines</strong> routes list only <strong>Amex Membership Rewards</strong> as a direct bank transfer partner, and <strong>American Airlines</strong> routes list only <strong>Citi ThankYou</strong>.</li>
        </ul>',
    ),
    array(
        'id'    => 'card-matching-and-companion-rules',
        'icon'  => 'credit-card',
        'title' => 'How Venue Credit Card Matches Are Ranked',
        'html'  => '<p>To keep guides focused and genuinely useful, venue pages cap primary recommendations at <strong>2–3 high-intent credit cards</strong> matched to the exact spend or redemption context:</p>
        <ul class="list-disc pl-5 space-y-1.5 text-sm">
            <li><strong>Chain Hotel Stays:</strong> Active co-branded cards for that exact hotel loyalty chain rank <code>#1</code> (e.g., <em>The World of Hyatt Credit Card</em> on Hyatt properties, <em>Hilton Honors</em> on Hilton stays, <em>Marriott Bonvoy</em> on Marriott stays, <em>IHG One Rewards Premier</em> on IHG stays), followed by 1–2 top transferable travel cards.</li>
            <li><strong>Dining &amp; Experiences:</strong> Restaurant guides prioritize 3x–4x dining cards (and flag eligible U.S. Resy &amp; Tock venues for enrolled Amex Platinum and Amex Gold dining statement credits), while activity guides surface flexible travel &amp; experience cards—never dining-only cards on theme parks or tours.</li>
            <li><strong>$0-Fee Companion Toggle:</strong> No-annual-fee companion cards (such as <em>Chase Freedom Unlimited&reg;</em>, <em>Chase Freedom Flex&reg;</em>, or <em>Bilt Blue</em>) are tucked inside an optional collapsed toggle so they are available when building a multi-card setup without cluttering the page.</li>
        </ul>',
    ),
);

get_template_part('template-parts/legal-page-shell', null, array(
    'slug'         => 'advertising-policy',
    'eyebrow'      => 'Advertiser Disclosure & Valuation Charter',
    'title'        => 'Advertising Policy & CPP Methodology',
    'subtitle'     => 'How Fun-na Travel maintains editorial independence, how affiliate compensation works, and the exact Cents-Per-Point (CPP) formula powering our hotel and transfer-partner rankings.',
    'last_updated' => 'December 2026',
    'sections'     => $sections,
));

get_footer();
