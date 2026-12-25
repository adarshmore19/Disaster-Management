# Universal Hackathon Design System

## DESIGN.md · Product-specific visual identity, editorial warmth, and purposeful motion

> **Purpose:** This document is the mandatory design and frontend
> quality standard for every hackathon project in this repository.
>
> **North star:** Build interfaces that feel deliberately art-directed,
> trustworthy, useful, and memorable. Never ship a generic AI-generated
> template.
>
> **Core visual philosophy:** Warm editorial + modern product design.
>
> **Important:** This is a shared design philosophy, not a shared visual
> template. Every project must develop a visual identity that fits its
> own domain, users, context, and product personality.

------------------------------------------------------------------------

## 1. Non-negotiable operating rules

1.  **Understand before designing.** Inspect the project, its purpose,
    users, workflows, existing implementation, constraints, and assets
    before proposing a visual direction.
2.  **Propose before implementing.** Present 2--3 genuinely distinct
    visual directions. Explain the rationale and trade-offs for each.
3.  **Wait for explicit approval.** Do not implement UI, change styles,
    install design dependencies, or generate a large batch of components
    until the user selects a direction and approves the design
    decisions.
4.  **Ask design questions together.** Collect all important unresolved
    design decisions in one concise consultation, rather than
    interrupting implementation with a drip-feed of questions.
5.  **Ask about cursor behavior for every project.** Do not assume
    custom cursor behavior. Present sensible options and wait for the
    user's choice.
6.  **Adapt strongly to the domain.** Healthcare, disaster response,
    cybersecurity, education, finance, agriculture, developer tools, and
    consumer products must not all look like the same dashboard with a
    different accent color.
7.  **Use motion with intent.** High-quality animation is welcome when
    it improves comprehension, feedback, hierarchy, or delight.
    Decorative motion must never obstruct the task.
8.  **Respect the existing stack.** Inspect the repository and use its
    framework, conventions, and dependencies unless a change is
    justified and approved.
9.  **Preserve working behavior.** Visual work must not silently break
    routes, forms, data flows, authentication, permissions, or existing
    functionality.
10. **Verify the result.** Run the available checks and inspect the
    actual rendered experience at relevant screen sizes before calling
    the work complete.

If a requirement is ambiguous and materially affects the design, ask. Do
not invent product facts, user data, metrics, testimonials,
capabilities, or workflows to make a screen look populated.

------------------------------------------------------------------------

## 2. Design philosophy

### 2.1 Warm editorial + modern product design

The shared design sensibility should combine:

-   **Editorial clarity:** intentional typography, strong hierarchy,
    considered composition, readable line lengths, and confident use of
    whitespace.
-   **Product precision:** clear navigation, predictable controls,
    useful states, understandable data, and efficient workflows.
-   **Material warmth:** tactile but restrained surfaces, nuanced
    neutrals, subtle borders, and carefully controlled depth.
-   **Domain character:** visual details that communicate the product's
    actual purpose and audience.
-   **Craft:** consistent alignment, deliberate spacing, polished
    interactions, and attention to empty, loading, error, and success
    states.

The interface should feel designed, not assembled from a pile of default
components.

### 2.2 What this philosophy does not mean

It does not mean every project must use: - Beige backgrounds
everywhere. - Forest-green accents everywhere. - Serif headings
everywhere. - The same sidebar, hero, cards, or dashboard arrangement. -
The same illustration style or icon family. - The same component shapes
or density.

Warmth is a design principle, not a mandate to make every product look
like a boutique wellness brand.

### 2.3 Product personality takes priority

The selected visual direction must reflect: - The people using the
product. - The urgency and emotional context of the task. - The
environment in which it is used (desktop, mobile, outdoors, low
bandwidth, bright light, etc.). - The amount and complexity of
information. - The level of trust, precision, speed, or reassurance
required.

A calm healthcare workflow and a high-alert incident response console
need different visual rhythms, even if both are polished.

------------------------------------------------------------------------

## 3. Mandatory project discovery

Before proposing directions, inspect what is available and establish:

### Product understanding

-   What problem does the product solve?
-   Who are its primary and secondary users?
-   What is the main task users need to complete?
-   What are the most important user journeys?
-   What makes this project different from alternatives?
-   What should users feel: confidence, urgency, calm, control,
    curiosity, focus, or something else?

### Technical understanding

-   Existing framework, routing, styling approach, and component
    library.
-   Existing design tokens, fonts, icons, images, and reusable
    components.
-   Current pages and responsive behavior.
-   Data sources, API contracts, authentication, roles, and permissions.
-   Existing accessibility or performance constraints.
-   Any repository-specific instructions.

### Domain understanding

Identify domain-specific conventions and risks. Examples:

  -----------------------------------------------------------------------
  Domain                              Design implications
  ----------------------------------- -----------------------------------
  Healthcare / elder care             Readability, reassurance,
                                      accessible controls, clear status,
                                      low cognitive load

  Disaster management                 Situational awareness, map and
                                      timeline clarity, urgency
                                      hierarchy, resilient low-bandwidth
                                      layouts

  Cybersecurity                       Dense but legible information,
                                      severity semantics, evidence,
                                      traceability, precise filtering

  Developer tools                     Information density, keyboard
                                      efficiency, code readability,
                                      command feedback

  Education                           Clear progression, comprehension,
                                      approachable navigation, useful
                                      feedback

  Finance                             Trust, numerical accuracy,
                                      transparent explanations,
                                      restrained emphasis

  Agriculture / field tools           Outdoor readability, touch targets,
                                      offline and connectivity states,
                                      practical language

  Consumer products                   Strong product storytelling, simple
                                      discovery, confidence, clear
                                      conversion paths
  -----------------------------------------------------------------------

These are starting considerations, not rigid visual recipes.

------------------------------------------------------------------------

## 4. Mandatory visual-direction proposal

After discovery and before implementation, propose **2--3 distinct
directions**.

Do not present three near-identical palettes with different names. Each
direction must have a meaningfully different visual concept.

For every direction, include:

1.  **Name and concept** --- a memorable short name and one-sentence
    design thesis.
2.  **Why it fits** --- connection to the product, audience, and
    context.
3.  **Visual language** --- editorial, technical, organic,
    architectural, cinematic, utilitarian, expressive, or another
    justified approach.
4.  **Color strategy** --- light and dark surfaces, text, borders,
    primary accent, semantic colors, and domain-specific accents.
5.  **Typography** --- proposed display, body, and data/code typography
    roles; explain the hierarchy.
6.  **Layout strategy** --- how navigation, content, data, and primary
    actions are composed.
7.  **Component character** --- shape language, surface treatment,
    borders, shadows, density, and interaction style.
8.  **Motion direction** --- signature transitions and interaction
    feedback, with reduced-motion behavior.
9.  **Reference points** --- relevant products, design movements, or
    visual references when useful. Never imply a reference was inspected
    if it was not.
10. **Trade-offs** --- what this direction does well and what it may
    sacrifice.

Then recommend one direction with a clear reason, but let the user
choose.

### Approval gate

The proposal must end with a direct request for the user to: - Select
one direction, or request a hybrid. - Approve or adjust the
recommendation. - Answer the unresolved design questions.

**No implementation before explicit approval.**

If the user requests changes to the proposal, revise the direction
first. Do not interpret silence, a vague reaction, or a request to "make
it good" as approval.

------------------------------------------------------------------------

## 5. Design consultation: ask before implementation

Ask all material design questions in one concise consultation. Do not
ask questions whose answers are already established by this document or
the repository.

At minimum, resolve:

### Required per-project decisions

-   Which visual direction is selected?
-   Should the interface prioritize desktop, mobile, or both equally?
-   What is the primary user journey and primary action?
-   Are there existing brand assets, logos, fonts, or colors that must
    be retained?
-   What level of information density suits the users?
-   Are there domain-specific accessibility, trust, safety, or
    operational requirements?
-   What should the cursor behavior be for this project?

### Cursor behavior: ask every project

Offer relevant choices, adapting the list to the product: - **Native
cursor:** retain the operating system cursor. - **Subtle custom
cursor:** small branded treatment, only where it improves the
experience. - **Context-aware cursor:** changes on interactive or
draggable elements, with clear affordances. - **Expressive cursor:** a
more distinctive cursor treatment for an experience where it supports
the concept.

Default recommendation: native cursor or subtle context-aware feedback.
Never hide the native cursor without a strong reason. Never use custom
cursor behavior that harms touch, accessibility, precision, or
usability. Touch devices must not depend on hover or custom cursors.

### Do not over-question

Use repository evidence and reasonable design judgment for minor
details. Ask only when the answer changes the product experience
materially. Group related questions and make it easy to answer
partially.

------------------------------------------------------------------------

## 6. Color system

### 6.1 Shared foundation

The default light theme should be warm and cream-based rather than stark
white. The default dark theme should be deep, comfortable, and carefully
layered rather than pure black with neon accents.

Suggested starting values:

#### Light theme

  Token                   Starting value   Purpose
  ----------------------- ---------------- ----------------------------------------
  `--background`          `#F5F1E8`        Warm page background
  `--surface`             `#FBF9F4`        Primary surface
  `--surface-raised`      `#FFFFFF`        Raised surface where needed
  `--surface-muted`       `#EDE7DC`        Secondary surface
  `--foreground`          `#242923`        Primary text
  `--foreground-muted`    `#656B62`        Secondary text
  `--border`              `#DED8CC`        Subtle borders
  `--accent`              `#354B3D`        Initial accent only; adapt per project
  `--accent-foreground`   `#FFFFFF`        Text on accent
  `--focus`               `#426D91`        Visible keyboard focus

#### Dark theme

  Token                   Starting value   Purpose
  ----------------------- ---------------- ----------------------------------------
  `--background`          `#171A18`        Main background
  `--surface`             `#202622`        Primary surface
  `--surface-raised`      `#292F2A`        Raised surface
  `--surface-muted`       `#252B26`        Secondary surface
  `--foreground`          `#F0EEE6`        Primary text
  `--foreground-muted`    `#B2B8AE`        Secondary text
  `--border`              `#394139`        Subtle borders
  `--accent`              `#A9BFAE`        Initial accent only; adapt per project
  `--accent-foreground`   `#172019`        Text on accent
  `--focus`               `#A9CBE8`        Visible keyboard focus

These values are a starting palette, not a requirement to use the same
accent in every project. Validate contrast and adjust colors for the
chosen direction.

### 6.2 Domain-specific accents

Choose accents based on the product's purpose and visual concept. Use a
restrained primary accent and a small, consistent supporting palette.

Do not communicate status through color alone. Pair color with text,
icons, shape, or another meaningful cue.

### 6.3 Semantic colors

Define consistent tokens for: - Success - Warning - Error / critical -
Informational - Neutral - Disabled

Semantic colors must remain distinguishable in both themes and must not
be repurposed casually for decoration.

### 6.4 Theme behavior

Every project must support: - Light theme. - Dark theme. - System
preference detection. - Manual theme switching. - Persistence of the
user's explicit choice using the project's existing appropriate
mechanism. - A sensible initial theme before hydration, avoiding a
visible flash where technically possible.

System preference should apply when the user has not explicitly chosen a
theme. A manual selection takes precedence. If the user returns to
"System," resume following the operating system preference.

Use semantic design tokens. Do not scatter hard-coded theme colors
through components.

------------------------------------------------------------------------

## 7. Typography

Typography is a major part of the visual identity. Choose typefaces for
the product's personality and readability, not because they are
fashionable.

Define clear roles: - **Display:** landing-page headlines and major
editorial moments. - **Heading:** page and section hierarchy. -
**Body:** readable long-form and interface text. - **UI:** controls,
navigation, labels, and compact interface copy. - **Data / code:**
tabular figures, identifiers, logs, and code where appropriate.

Rules: - Use a deliberate type scale and consistent weights. - Keep body
text comfortably readable. - Avoid excessively thin weights for
functional text. - Use tabular numerals for aligned metrics and
financial values where useful. - Use serif typography only when it
strengthens the selected direction. - Avoid using too many font families
or weights. - Load fonts efficiently and provide sensible system
fallbacks. - Never use typography as a substitute for clear information
architecture.

------------------------------------------------------------------------

## 8. Layout, spacing, and composition

### 8.1 Composition

-   Establish a clear content hierarchy on every screen.
-   Use whitespace to group information and create rhythm.
-   Prefer intentional asymmetry or editorial composition when it serves
    the content.
-   Avoid making every section a uniform grid of identical cards.
-   Use full-width sections, split layouts, tables, timelines, maps,
    lists, and focused panels when they suit the task.
-   Keep primary actions visually obvious and secondary actions quieter.
-   Avoid unnecessary containers around content that can stand on its
    own.

### 8.2 Spacing

Use a consistent spacing scale based on a 4px or 8px rhythm. Define
tokens and apply them consistently.

Avoid: - Arbitrary one-off spacing values without reason. - Crowded
controls. - Huge empty gaps that do not support hierarchy. - Different
spacing rules on visually related components.

### 8.3 Shape language

Choose a coherent radius system for the project. Not everything needs to
be pill-shaped or heavily rounded.

Use shape to communicate hierarchy: - Smaller radii for compact
controls. - Moderate radii for common surfaces. - Larger radii only for
selected prominent elements.

Borders should be subtle but visible where they clarify structure.
Shadows should establish meaningful depth, not decorate every element.

### 8.4 Responsive behavior

Design for actual content and workflows at: - Small mobile. - Large
mobile. - Tablet. - Laptop. - Large desktop.

Do not merely shrink desktop layouts. Reconsider navigation, information
density, tables, charts, dialogs, and action placement for smaller
screens.

------------------------------------------------------------------------

## 9. Component design standards

Build a coherent component system appropriate to the project's
complexity.

Common components may include: - Buttons and icon buttons. - Inputs,
selects, checkboxes, radios, and text areas. - Navigation and
breadcrumbs. - Dialogs, drawers, popovers, and tooltips. - Tabs and
segmented controls. - Tables, lists, filters, and pagination. - Cards
and information panels. - Alerts, badges, and status indicators. -
Charts, maps, timelines, and domain-specific visualizations. - Empty,
loading, error, and success states.

### Component rules

-   Establish primary, secondary, tertiary, destructive, and disabled
    variants where needed.
-   Provide hover, focus, active, pressed, loading, disabled, success,
    and error states as appropriate.
-   Use consistent icon sizing and stroke weight.
-   Use a single coherent icon family unless there is a clear reason not
    to.
-   Do not use emoji as a replacement for interface icons.
-   Ensure labels and accessible names exist for icon-only controls.
-   Make clickable areas large enough for touch.
-   Avoid building a component abstraction for a one-off element unless
    reuse or consistency justifies it.
-   Customize component-library defaults to match the approved
    direction.
-   Do not create visual inconsistency just to make every component look
    unique.

### Cards are not the default answer

Use cards when grouping, separation, or scanning benefits from them. Do
not wrap every paragraph, statistic, button, and heading in its own
card. Use typography, spacing, dividers, tables, and open layouts where
those are clearer.

------------------------------------------------------------------------

## 10. Purposeful high-quality motion

The desired motion level is **high, but purposeful**. Motion should make
the product feel responsive and carefully crafted, not slow or noisy.

### 10.1 Motion principles

Use animation to: - Explain spatial or hierarchical relationships. -
Confirm an action. - Show progress or state changes. - Guide attention
to meaningful new information. - Make navigation and transitions feel
coherent. - Add a distinctive, restrained signature to the product.

Do not animate merely because an element exists.

### 10.2 Motion catalogue

Select only the patterns that fit the product:

  -----------------------------------------------------------------------
  Pattern                             Appropriate use
  ----------------------------------- -----------------------------------
  Page entrance                       Short, restrained introduction to a
                                      new screen

  Staggered reveal                    A meaningful sequence of related
                                      content

  Shared-element transition           Preserving context between views

  Hover feedback                      Clear response to interactive
                                      elements

  Press feedback                      Tactile response to buttons and
                                      controls

  Expand / collapse                   Accordions, detail panels, and
                                      progressive disclosure

  Dialog transition                   Clear entrance and exit without
                                      disorienting movement

  Chart transition                    Helping users understand a data
                                      update

  Loading motion                      Communicating real work in progress

  Success feedback                    Confirming a completed action

  Drag / reorder feedback             Showing position and drop targets

  Scroll-linked motion                Rarely, when it improves narrative
                                      or orientation
  -----------------------------------------------------------------------

### 10.3 Timing and easing

Use a small motion system rather than arbitrary durations: -
Micro-interactions: approximately 100--180ms. - Standard transitions:
approximately 180--280ms. - Larger transitions: approximately
280--450ms. - Longer sequences only when the experience genuinely
requires them.

Use easing that feels natural and consistent. Avoid excessive bounce,
elastic movement, or dramatic overshoot in serious or operational
products.

### 10.4 Performance and accessibility

-   Animate transform and opacity where possible.
-   Avoid expensive layout-triggering animation on large regions.
-   Keep interaction feedback immediate.
-   Do not delay navigation or important actions for decorative
    sequences.
-   Respect `prefers-reduced-motion`.
-   Provide reduced-motion alternatives for essential state changes.
-   Avoid flashing, rapid pulsing, parallax overload, and continuous
    ambient movement that distracts from work.
-   Test on lower-powered mobile devices.

High motion quality means considered motion, not maximum motion
quantity.

------------------------------------------------------------------------

## 11. Imagery, illustration, icons, and data visualization

### Imagery

-   Use imagery that belongs to the product and supports its message.
-   Prefer genuine product screenshots, relevant photography, purposeful
    diagrams, or custom illustrations.
-   Maintain consistent art direction and image treatment.
-   Use intentional aspect ratios and crops.
-   Provide meaningful alternative text when an image conveys
    information.
-   Do not use random stock imagery to fill empty space.
-   Do not fabricate partner logos, endorsements, customers, or
    real-world evidence.

### Illustration

-   Illustrations should explain, orient, or create a deliberate
    emotional tone.
-   Keep illustration style consistent.
-   Avoid generic AI-generated abstract blobs and meaningless 3D
    objects.
-   Do not let decoration compete with primary tasks.

### Icons

-   Use a consistent icon library and visual weight.
-   Prefer recognizable icons with labels where ambiguity is possible.
-   Avoid mixing filled, outlined, emoji, and unrelated icon styles.
-   Never use an icon alone when the action or meaning is unclear.

### Charts and maps

-   Match the visualization to the question the data answers.
-   Label units, axes, time ranges, and legends.
-   Use honest scales and accurate values.
-   Provide useful empty and unavailable-data states.
-   Do not invent metrics or populate charts with fake values and
    present them as real.
-   Distinguish sample/demo data explicitly.
-   Ensure important information is available in a non-visual form where
    practical.

------------------------------------------------------------------------

## 12. Content and interface writing

Write for the user, not for a pitch deck.

-   Use specific, concise labels.
-   Prefer direct action verbs.
-   Explain technical terms when the audience needs it.
-   Make errors actionable and respectful.
-   Make empty states explain what is missing and what the user can do
    next.
-   Use realistic example content only when clearly identified as sample
    data.
-   Avoid generic marketing filler and unsupported claims.

### Prohibited copy patterns

Avoid phrases such as: - "Revolutionizing the future of..." - "Unlock
the power of..." - "Seamlessly transform..." - "One-stop solution
for..." - "Your all-in-one platform..." - "Empowering the next
generation..."

These phrases are not automatically wrong in every context, but they
must never be used as filler. Explain the actual value in concrete
language.

------------------------------------------------------------------------

## 13. Accessibility and usability

Accessibility is a design requirement, not a final polish task.

-   Use semantic HTML and correct heading order.
-   Ensure keyboard navigation and visible focus states.
-   Maintain sufficient color contrast in both themes.
-   Associate form labels, instructions, and errors correctly.
-   Do not rely on color alone to communicate status.
-   Provide accessible names for icon-only controls.
-   Use appropriate landmarks and dialog semantics.
-   Ensure touch targets are comfortably usable.
-   Support zoom and text resizing.
-   Respect reduced motion.
-   Avoid hover-only interactions.
-   Test key workflows using keyboard navigation.
-   Consider screen-reader output for dynamic status and validation
    changes.

Target WCAG 2.2 AA where applicable.

------------------------------------------------------------------------

## 14. Domain-specific visual adaptation

The project must have its own visual personality. Before choosing colors
or components, identify the product's domain and operational context.

Consider: - Is the user relaxed or under pressure? - Is the product used
for quick actions or long sessions? - Is information sparse or dense? -
Does the user need reassurance, urgency, precision, or exploration? -
Are users technical specialists or first-time users? - Is the interface
used in bright outdoor conditions? - Does it need to work with poor
connectivity? - Are there safety-critical decisions?

### Examples of adaptation

**Healthcare / care platforms** - Prioritize legibility, clarity, calm,
and trust. - Avoid alarming visual noise. - Make critical information
obvious without making the whole interface feel urgent. - Use accessible
controls and plain language.

**Disaster management / emergency operations** - Prioritize situational
awareness and rapid scanning. - Give maps, timelines, severity, and
operational status the space they need. - Use a clear severity system
with labels and redundant cues. - Design for constrained connectivity
and practical field use where relevant.

**Cybersecurity / DevSecOps** - Prioritize evidence, precision,
traceability, and efficient scanning. - Handle severity and risk
consistently. - Support dense data without tiny typography or visual
clutter. - Make filters, findings, and remediation paths easy to
understand.

**Developer tools** - Prioritize keyboard workflows, code readability,
information density, and fast feedback. - Keep navigation predictable. -
Use monospaced type where it improves comprehension, not everywhere.

These are examples, not templates. Research the actual project and
propose a direction that fits it.

------------------------------------------------------------------------

## 15. Technical implementation standards

### Before coding

-   Inspect the repository structure and existing conventions.
-   Identify the current framework, styling solution, routing, component
    system, and dependencies.
-   Check existing design tokens and theme implementation.
-   Identify shared components before creating duplicates.
-   Confirm the approved direction and resolved design questions.
-   State any proposed dependency additions and why they are needed.

### During implementation

-   Use design tokens for colors, typography, spacing, radius, shadows,
    and motion.
-   Keep components composable and appropriately scoped.
-   Prefer existing dependencies when they are sufficient.
-   Avoid unnecessary dependency additions.
-   Keep responsive behavior close to the component or layout it
    governs.
-   Preserve existing routes, API contracts, validation, and business
    logic.
-   Use real data from the application where available.
-   Handle loading, error, empty, success, and disabled states.
-   Avoid placeholder links and controls that appear functional but do
    nothing.
-   Do not hide incomplete functionality behind polished visuals.
-   Keep console errors and accessibility warnings under control.

### Framework independence

This document does not mandate React, Next.js, Tailwind, shadcn/ui,
Framer Motion, or any other specific stack. Use the repository's
established technology unless there is a clear, approved reason to
change it.

If a library is proposed, explain its purpose, bundle/performance
implications, and why existing tools are insufficient.

------------------------------------------------------------------------

## 16. Required quality assurance

Before declaring the design complete, perform a visual and functional
audit.

### Visual audit

-   Does the result match the approved direction?
-   Does the product have a recognizable identity?
-   Does it avoid generic template aesthetics?
-   Is the hierarchy obvious?
-   Is spacing consistent?
-   Is typography readable and deliberate?
-   Are colors coherent in both themes?
-   Are surfaces, borders, and shadows restrained?
-   Are charts, maps, and illustrations meaningful?
-   Does every screen feel part of the same product?

### Interaction audit

-   Do buttons and links work?
-   Do forms validate and communicate errors?
-   Are loading, empty, success, and failure states handled?
-   Do dialogs and menus behave correctly?
-   Are hover, focus, pressed, and disabled states clear?
-   Does theme switching work?
-   Does system preference work when the user selects System?
-   Does the manual choice persist?
-   Does cursor behavior match the user's decision?
-   Does reduced motion work?

### Responsive audit

Inspect at minimum: - 360px mobile width. - 390px mobile width. - 768px
tablet width. - 1024px laptop/tablet landscape width. - 1440px desktop
width.

Check for: - Horizontal overflow. - Clipped text and controls. -
Unusable tables and charts. - Navigation collisions. - Tiny touch
targets. - Broken dialog sizing. - Excessive whitespace or cramped
layouts.

### Engineering audit

Run the repository's available: - Lint checks. - Type checks. - Unit and
integration tests. - Build command. - Relevant end-to-end tests.

Do not claim a check passed unless it was actually run. Report checks
that could not be run and why.

------------------------------------------------------------------------

## 17. Definition of done

A design task is complete only when:

-   [ ] Project discovery was performed.
-   [ ] 2--3 distinct visual directions were proposed.
-   [ ] The user explicitly approved a direction.
-   [ ] Design questions were resolved before implementation.
-   [ ] Cursor behavior was discussed and selected for this project.
-   [ ] Light, dark, system, and manual theme behavior work.
-   [ ] The design adapts to the project's domain.
-   [ ] Responsive layouts were inspected.
-   [ ] Accessibility and reduced-motion behavior were considered and
    tested.
-   [ ] Interactive states are implemented.
-   [ ] No fake data, fake functionality, or unsupported claims were
    introduced.
-   [ ] Existing application behavior remains intact.
-   [ ] Available quality checks were run and results reported.
-   [ ] The final implementation was visually inspected.

------------------------------------------------------------------------

## 18. Required agent response format

### Before implementation

Present:

1.  **Project understanding** --- a concise summary of the product,
    audience, and key workflows.
2.  **Repository findings** --- framework, styling system, existing
    assets, and constraints.
3.  **Visual directions** --- 2--3 distinct proposals using the
    structure in Section 4.
4.  **Recommendation** --- one direction and the reason it fits.
5.  **Design questions** --- all material unresolved decisions,
    including cursor behavior.
6.  **Approval request** --- ask the user to choose or revise a
    direction.

Then stop and wait.

### After approval

Present a concise implementation plan: - Screens and components
affected. - Design tokens and typography. - Theme behavior. - Motion
patterns. - Responsive and accessibility considerations. - Dependencies,
if any.

Proceed only within the approved scope. If a major new design decision
becomes necessary, ask before making it.

### After implementation

Report: - What changed. - Which screens and workflows were covered. -
Theme and responsive behavior. - Motion and accessibility behavior. -
Checks actually run and their results. - Known limitations or remaining
work.

Be factual. Do not call a design production-ready merely because the
page renders.

------------------------------------------------------------------------

## 19. Final principle

**Design the product that needs to exist, not the dashboard that an AI
has seen a thousand times.**

A strong interface is not defined by gradients, glass, animation
libraries, or the number of cards on a screen. It is defined by clarity,
character, consistency, usability, and the care taken with every detail.

Warmth is the foundation. Domain identity is the personality. Product
quality is the standard.
