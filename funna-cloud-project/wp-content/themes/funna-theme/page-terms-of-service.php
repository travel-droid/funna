<?php
/**
 * Template Name: Terms of Service
 * Description: Terms of Service covering informational points/award estimates, irreversible point transfers, visa verification, photo licensing attributions, and liability limits.
 */
get_header();

$sections = array(
    array(
        'id'    => 'acceptance-and-editorial-nature',
        'icon'  => 'file-text',
        'title' => 'Editorial & Informational Purpose Only',
        'html'  => '<p>Welcome to Fun-na Travel (<strong>fun-na.com</strong>). By accessing or using our website, interactive calculators, Points Finder, hotel comparison tools, or emailed itineraries, you agree to these Terms of Service.</p>
        <p>All content published on Fun-na Travel is provided strictly for <strong>general informational and educational travel-planning purposes</strong>. Fun-na Travel is not a bank, credit card issuer, registered financial advisor, tax advisor, or licensed travel agency of record. Nothing on this site constitutes personalized financial, credit, legal, or tax advice.</p>',
    ),
    array(
        'id'    => 'dynamic-award-pricing-and-card-terms',
        'icon'  => 'trending-up',
        'title' => 'Dynamic Award Pricing, Cash Rates & Card Offer Terms',
        'html'  => '<p>Hotel award charts, airline mileage pricing, nightly cash rates, resort fees, elite status benefits, and credit card welcome offers change frequently and are controlled solely by the respective loyalty programs and financial institutions:</p>
        <ul class="list-disc pl-5 space-y-1.5 text-sm">
            <li><strong>Estimates, Not Guarantees:</strong> Nightly point ranges, typical cash rate bands, Cents-Per-Point (CPP) calculations, and flight sweet spots reflect our editorial research as of each guide&rsquo;s verification date—not real-time live inventory or a binding price quote.</li>
            <li><strong>Issuer Eligibility Rules:</strong> Credit card welcome bonuses (including variable &ldquo;as high as&rdquo; offers from American Express), spend requirements, annual fees, and statement credits (such as Resy/Tock dining credits or portal hotel credits) are subject to credit approval, enrollment requirements, and issuer eligibility rules. Always review the official Rates &amp; Fees and offer terms on the issuer&rsquo;s application page before applying.</li>
        </ul>',
    ),
    array(
        'id'    => 'verify-before-transferring-points',
        'icon'  => 'alert-triangle',
        'title' => 'Verify Live Space, Ratios & Visas Before Transferring Points',
        'html'  => '<p><strong>Point Transfers Are Irreversible:</strong> Transfers from bank programs (Chase Ultimate Rewards, American Express Membership Rewards, Bilt Rewards, Capital One Miles, and Citi ThankYou) to airline and hotel loyalty programs are almost universally one-way and permanent.</p>
        <p>Before initiating any points transfer or non-refundable booking, you are solely responsible for:</p>
        <ul class="list-disc pl-5 space-y-1.5 text-sm">
            <li>Confirming live saver/standard award availability directly on the airline or hotel loyalty website for your exact dates and party size.</li>
            <li>Verifying the live transfer ratio and transfer speed inside your bank portal (including card-specific or date-dependent ratios such as Chase Sapphire Reserve&reg; <code>1:1</code> vs. Sapphire Preferred&reg; <code>4:3</code> to World of Hyatt, or Bilt Rewards&rsquo; scheduled January 1, 2027 transition from <code>1:1</code> to <code>4:3</code> for World of Hyatt).</li>
            <li>Confirming current passport validity (typically 6+ months beyond travel), tourist visas, electronic travel authorizations (ETAs/ETIAS/NZeTA), vaccinations, and local safety advisories via official government consular sources.</li>
        </ul>',
    ),
    array(
        'id'    => 'third-party-bookings',
        'icon'  => 'compass',
        'title' => 'Third-Party Reservations, Tickets & Retail Purchases',
        'html'  => '<p>Fun-na Travel links out to independent third-party platforms—including hotel and tour providers via Stay22, Booking.com, Expedia, Viator, and GetYourGuide; restaurant reservation platforms such as Resy, Tock, and OpenTable; Google Flights; Amazon; and card issuers. Any reservation, ticket purchase, retail order, or credit card application happens directly between you and that third party under their terms, cancellation rules, and customer-service policies.</p>',
    ),
    array(
        'id'    => 'intellectual-property-and-photo-licensing',
        'icon'  => 'camera',
        'title' => 'Intellectual Property & Photography Attributions',
        'html'  => '<p><strong>Fun-na Content &amp; Tools:</strong> All original editorial reviews, structured data rankings, Cents-Per-Point models, custom code, and brand elements (&ldquo;Fun-na Travel&rdquo;) are protected by copyright and applicable intellectual property laws. You may share links and personal itineraries freely, but automated scraping, bulk republication, or commercial redistribution without written consent is prohibited.</p>
        <p><strong>Licensed Photography:</strong> Hero and destination imagery on Fun-na Travel is sourced from licensed photographers via the <strong>Unsplash API</strong> (under the Unsplash License) and <strong>Wikimedia Commons</strong> (under Creative Commons CC0, Public Domain, CC BY, and CC BY-SA licenses). Photographer credits, license designations, and source links are displayed directly on our hero headers. If you are a rights holder with an attribution question or update request, please contact <a href="mailto:travel@fun-na.com" class="text-funna-teal font-bold underline hover:text-funna-navy">travel@fun-na.com</a> for prompt resolution.</p>',
    ),
    array(
        'id'    => 'limitation-of-liability',
        'icon'  => 'scale',
        'title' => 'Disclaimer of Warranties & Limitation of Liability',
        'html'  => '<p>Fun-na Travel and its contributors provide this website on an &ldquo;as-is&rdquo; and &ldquo;as-available&rdquo; basis without warranties of any kind, express or implied. To the fullest extent permitted by applicable law, Fun-na Travel shall not be liable for any direct, indirect, incidental, or consequential damages arising from reliance on award pricing estimates, point transfers, loyalty program devaluations, denied credit card applications, restaurant/tour cancellations, or travel disruptions.</p>
        <p>We may update these Terms of Service periodically to reflect new features or loyalty landscape changes; the &ldquo;Last Updated&rdquo; badge at the top of this page indicates the effective revision. Questions may be directed to <a href="mailto:travel@fun-na.com" class="text-funna-navy font-black underline hover:text-funna-red">travel@fun-na.com</a>.</p>',
    ),
);

get_template_part('template-parts/legal-page-shell', null, array(
    'slug'         => 'terms-of-service',
    'eyebrow'      => 'Reader Terms & Disclaimers',
    'title'        => 'Terms of Service',
    'subtitle'     => 'Important reader terms regarding dynamic airline and hotel award estimates, irreversible bank-point transfers, travel documentation, photo attributions, and third-party bookings.',
    'last_updated' => 'December 2026',
    'sections'     => $sections,
));

get_footer();
