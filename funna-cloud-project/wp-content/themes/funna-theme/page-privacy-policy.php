<?php
/**
 * Template Name: Privacy Policy
 * Description: Comprehensive Privacy Policy covering GA4, Cloudflare edge caching, localStorage My Trip state, voluntary email opt-ins, and affiliate redirects.
 */
get_header();

$sections = array(
    array(
        'id'    => 'privacy-overview',
        'icon'  => 'shield-check',
        'title' => 'Privacy-First, Cookie-Light Architecture',
        'html'  => '<p>Fun-na Travel (<strong>fun-na.com</strong>) is built as a fast, stateless travel and credit-card points research platform. You do not need to create an account or log in to browse our destination guides, Cents-Per-Point (CPP) hotel rankings, transfer partner matrices, or credit card comparisons.</p>
        <p>Our public pages are served without PHP session cookies or cross-site behavioral advertising trackers so you can research award redemptions privately and at edge-cached speed.</p>',
    ),
    array(
        'id'    => 'local-storage-trip-drawer',
        'icon'  => 'bookmark',
        'title' => 'Client-Side Browser Storage (My Trip & Compare)',
        'html'  => '<p>When you save hotels, restaurants, or activities to your <strong>My Trip</strong> shortlist or add properties to our side-by-side <strong>Compare</strong> tray, your selections are stored locally inside your own web browser using standard HTML5 <code>localStorage</code> and <code>sessionStorage</code> keys:</p>
        <ul class="list-disc pl-5 space-y-1.5 text-sm">
            <li><code>funna_trip_v1</code> — stores your saved shortlist post IDs, trip length (nights), and traveler count locally in your browser without setting tracking cookies.</li>
            <li><code>funna_compare_v1</code> — stores up to 3 selected hotel IDs for head-to-head comparison on <code>/compare/</code>.</li>
            <li><code>funna_search_idx_v7</code> — caches our public search directory in <code>sessionStorage</code> for 30 minutes so instant typeahead search feels immediate.</li>
        </ul>
        <p>This browser-stored data stays on your device unless you explicitly click <strong>Copy Shareable Trip Link</strong> (which encodes your public post IDs into a URL query string such as <code>?trip=101,204</code>) or voluntarily submit your email address to receive your saved itinerary. You can wipe your shortlist at any time by clicking <strong>Clear All</strong> inside the My Trip drawer or clearing site data in your browser.</p>',
    ),
    array(
        'id'    => 'analytics-and-edge-security',
        'icon'  => 'bar-chart-3',
        'title' => 'GA4, Microsoft Clarity & Cloudflare Edge Security',
        'html'  => '<p><strong>Google Analytics 4 (GA4):</strong> We use Google Analytics 4 to measure aggregate page views, search queries that return zero results, calculator engagement, and outbound partner clicks (such as credit card offer clicks, Stay22 hotel/tour lookups, and Google Flights searches). GA4 processes anonymized technical metadata (browser type, viewport size, approximate region, and referring page) to help us improve site performance and content accuracy. You may opt out at any time using the official <a href="https://tools.google.com/dlpage/gaoptout" target="_blank" rel="noopener noreferrer" class="text-funna-teal font-bold underline hover:text-funna-navy">Google Analytics Opt-out Browser Add-on</a> or browser privacy controls.</p>
        <p><strong>Microsoft Clarity Behavioral Analytics:</strong> When enabled, we partner with Microsoft Clarity to understand how readers navigate our destination guides, filters, and points calculators through aggregate click/scroll heatmaps and anonymized session replays so we can fix layout friction and mobile usability issues. All email and form input fields on Fun-na Travel are strictly masked (<code>data-clarity-mask="true"</code>) so personal text entries are never captured, and you can review Microsoft&rsquo;s data practices in the <a href="https://privacy.microsoft.com/en-us/privacystatement" target="_blank" rel="noopener noreferrer" class="text-funna-teal font-bold underline hover:text-funna-navy">Microsoft Privacy Statement</a>.</p>
        <p><strong>Cloudflare &amp; Google Cloud Edge Caching:</strong> Traffic to <code>fun-na.com</code> is delivered and protected via Cloudflare DNS/edge security and Google Cloud Run infrastructure. Network edge servers process standard HTTP request headers and IP addresses transiently to defend against automated abuse, DDoS attacks, and malicious bots, and to serve cached public HTML pages.</p>',
    ),
    array(
        'id'    => 'email-itineraries-and-alerts',
        'icon'  => 'mail-check',
        'title' => 'Voluntary Email Itineraries & Award Alerts',
        'html'  => '<p>If you voluntarily enter your email address in the <strong>Email Me This Itinerary + Award Alerts</strong> form inside the My Trip drawer or in our footer signup box:</p>
        <ul class="list-disc pl-5 space-y-1.5 text-sm">
            <li>We store your email address, submission source (<code>trip_drawer</code> or <code>footer</code>), timestamp, and—if submitted from My Trip—your saved itinerary snapshot so we can send your formatted trip summary and occasional high-value points &amp; award sweet-spot updates.</li>
            <li>To prevent automated spam without intrusive CAPTCHAs or cookies, our submission endpoint applies a temporary, one-way cryptographic hash of the requesting IP address stored as a short-lived 1-hour rate-limit counter.</li>
            <li><strong>Zero Sale of Personal Data:</strong> We never sell, rent, or trade your email address to data brokers, banks, hotels, or third-party marketers.</li>
            <li><strong>Easy Opt-Out:</strong> You may unsubscribe or request permanent deletion of your email record at any time by clicking the unsubscribe link in any update or emailing <a href="mailto:travel@fun-na.com" class="text-funna-teal font-bold underline hover:text-funna-navy">travel@fun-na.com</a>.</li>
        </ul>',
    ),
    array(
        'id'    => 'outbound-affiliate-redirects',
        'icon'  => 'external-link',
        'title' => 'Outbound Affiliate, Booking & Issuer Links',
        'html'  => '<p>Our guides include outbound links to third-party travel booking platforms, dining reservation systems, retail partners, and financial institutions—including <strong>Stay22</strong> (routing to Booking.com, Expedia, Viator, and GetYourGuide), <strong>Amazon Associates</strong>, <strong>Resy</strong>, <strong>Tock</strong>, <strong>OpenTable</strong>, <strong>Google Flights</strong>, and credit card issuers or referral portals (including Chase, American Express, Bilt, Capital One, and Citi).</p>
        <p>When you click an outbound link (marked with <code>rel="nofollow sponsored noopener"</code> where compensated), the destination partner may set its own affiliate attribution cookie or referral parameter on their domain to credit Fun-na if you complete a qualifying booking, purchase, or approved application. Once you leave <code>fun-na.com</code>, your interaction is governed by that third party&rsquo;s own privacy policy and terms. For full details on partner compensation, see our <a href="' . esc_url(home_url('/advertising-policy/')) . '" class="text-funna-red font-extrabold underline hover:text-funna-navy">Advertising Policy &amp; CPP Methodology</a>.</p>',
    ),
    array(
        'id'    => 'privacy-rights-and-contact',
        'icon'  => 'user-check',
        'title' => 'Your Privacy Rights & Contact Information',
        'html'  => '<p>Depending on your state or country of residence (including California CCPA/CPRA, Virginia, Colorado, and EEA/UK GDPR), you have the right to request access to, correction of, or deletion of any personal information (such as an email address you submitted) held by Fun-na Travel.</p>
        <p>To exercise any privacy right or ask a question, email our team at <a href="mailto:travel@fun-na.com" class="text-funna-navy font-black underline hover:text-funna-red">travel@fun-na.com</a>. We respond to all verified privacy inquiries within 15 business days.</p>',
    ),
);

get_template_part('template-parts/legal-page-shell', null, array(
    'slug'         => 'privacy-policy',
    'eyebrow'      => 'Privacy & Data Transparency',
    'title'        => 'Privacy Policy',
    'subtitle'     => 'How Fun-na Travel protects your privacy with cookie-free public edge caching, browser-local trip planning, transparent analytics, and zero data brokerage.',
    'last_updated' => 'December 2026',
    'sections'     => $sections,
));

get_footer();
