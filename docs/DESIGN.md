DESIGN.md
Universal Product Design System for Hackathon Projects
Design thesis: Warm editorial character, modern product precision, and unmistakable domain identity.

This document is a design constitution, not a visual template. Every project must feel like a thoughtfully art-directed product with its own personality. The goal is not merely to make interfaces clean. The goal is to make them distinctive, layered, expressive, usable, and technically credible.

Default ambition: More considered than a template, more expressive than a plain dashboard, and more usable than a Dribbble concept.

0. The non-negotiable design contract
This file governs how design work is proposed, approved, implemented, and evaluated.
1. Understand the product before designing it. Inspect the repository, product purpose, users, workflows, data, technical constraints, and existing assets.
2. Propose 2–3 genuinely different visual directions. Do not offer the same layout with three different accent colors.
3. Show the visual idea, not just describe adjectives. Each direction must include a palette, typography, layout concept, visual motifs, component character, motion language, and a screen-level composition.
4. Wait for explicit approval. Do not implement the visual system, modify existing UI, install design dependencies, or generate pages before the user chooses or approves a direction.
5. Ask all material design questions together. Do not drip-feed questions throughout implementation.
6. Ask about cursor behavior for every project. Never assume custom cursor behavior.
7. Adapt strongly to the domain. Healthcare, disaster response, cybersecurity, developer tools, education, agriculture, and consumer products must not look like the same SaaS dashboard wearing different colors.
8. Aim for visual richness, not visual noise. A page should have a deliberate composition, focal point, depth, texture, and visual rhythm. Do not confuse minimalism with emptiness.
9. Use high but purposeful motion. Motion should support hierarchy, feedback, continuity, storytelling, or delight.
10. Preserve product functionality. Do not sacrifice real workflows, accessibility, performance, or responsive behavior for visual effects.
11. Inspect the actual rendered result. A design is not complete because the code compiles.
If the user asks for a visual change, treat that as permission to revise the proposal or approved direction, not as blanket permission to redesign unrelated screens.
1. The visual ambition
1.1 The target feeling
The shared design philosophy is Warm Editorial × Modern Product × Art-Directed Depth.

The visual language should combine:
- Editorial confidence: expressive typography, deliberate hierarchy, strong composition, asymmetric layouts, and considered whitespace.
- Modern product craft: precise controls, strong interaction states, useful data layouts, and predictable workflows.
- Material richness: layered surfaces, tactile details, subtle texture, controlled lighting, tonal contrast, and dimensionality.
- Visual storytelling: custom diagrams, maps, illustrations, photography, data visualizations, and product-specific motifs.
- Domain character: visual choices that make the product feel native to its problem space.
- Motion with personality: responsive interactions, meaningful transitions, and occasional signature moments.
The result should not feel sterile, generic, or like a starter template with a new logo.
1.2 Do not overcorrect into bland minimalism
The following are not acceptable as a complete design strategy:
- A plain cream background, a centered heading, and a row of three cards.
- A generic sidebar, topbar, and grid of identical statistic cards on every project.
- A single accent color doing all the visual work.
- Default typography with slightly larger font sizes.
- Empty space used as a substitute for composition.
- A page made entirely of white surfaces with thin gray borders.
- A dashboard that contains no distinctive visual anchor.
- A hero section that is just a heading, paragraph, and two buttons.
- A generic abstract gradient or floating orb used to make the page appear designed.
Minimal can be beautiful. Minimal must not mean unfinished.
1.3 Visual richness checklist
Every major screen should intentionally use several of these techniques, selected for the product:
- A clear visual focal point.
- Strong scale contrast in typography.
- A distinctive layout composition.
- At least one project-specific visual motif.
- Layered surface hierarchy.
- Deliberate use of light, shadow, borders, or tonal contrast.
- A purposeful graphic, diagram, visualization, map, or image.
- A clear rhythm between dense and quiet sections.
- Carefully designed micro-interactions.
- A memorable detail that belongs to this product.
Do not force every technique onto every screen. Use them to make the experience feel composed rather than decorated.
2. Design principles
2.1 Warmth is a foundation, not a palette prison
The default light theme uses warm cream and nuanced neutrals rather than stark white. The dark theme uses layered charcoal and carefully selected tonal surfaces rather than pure black with random neon.

However:
- The domain may require a different accent palette.
- The approved visual direction may use strong color fields, dark editorial surfaces, muted earth tones, or high-contrast technical colors.
- Cream should not dominate every screen if it harms the product's purpose.
- Forest green is not a mandatory brand color.
- Serif typography is not mandatory.
- Glassmorphism is not mandatory.
The shared quality is warmth, intentionality, and material care, not identical colors.
2.2 One product, one recognizable visual world
Every project needs a coherent visual vocabulary:
- A color story.
- A typography system.
- A shape language.
- A surface and depth language.
- A layout grammar.
- A graphic or illustration language.
- A motion signature.
- A set of interaction conventions.
These choices must reinforce one another. Do not combine unrelated visual trends just because each looks attractive in isolation.
2.3 Design for the real context
Ask:
- Is the user under pressure or exploring?
- Is the product used for seconds or hours?
- Is information sparse or dense?
- Is the user a specialist or a first-time visitor?
- Is the interface used on a phone, desktop, tablet, or outdoors?
- Does it need to work with weak connectivity?
- Is trust, speed, precision, reassurance, or discovery the dominant need?
A calm elder-care experience and an emergency operations console should have different visual rhythms, density, and contrast.
3. Mandatory discovery before visual proposals
Before proposing directions, inspect the repository and establish:
Product discovery
- Product purpose and problem statement.
- Primary and secondary audiences.
- Main user journeys and highest-value actions.
- Core differentiator.
- Product maturity: prototype, hackathon demo, MVP, or production.
- Emotional context and trust requirements.
- Content and data that must be represented accurately.
Technical discovery
- Framework, routing, styling system, and component library.
- Existing tokens, fonts, icons, illustrations, and imagery.
- Current screens and responsive behavior.
- API contracts, data models, authentication, roles, and permissions.
- Existing tests, build commands, and performance constraints.
- Repository instructions and conventions.
Domain discovery
Identify domain-specific conventions, risks, and visual opportunities. These examples are prompts, not templates:
Domain	Important design considerations
Healthcare / elder care	Legibility, reassurance, plain language, accessible controls, calm hierarchy
Disaster management	Situational awareness, maps, timelines, alert hierarchy, field usability, offline states
Cybersecurity / DevSecOps	Evidence, severity, traceability, dense but readable data, precise filtering
Developer tools	Keyboard efficiency, code readability, high information density, fast feedback
Education	Progression, comprehension, motivation, approachable navigation
Finance	Trust, numerical accuracy, transparency, restrained emphasis
Agriculture / field tools	Outdoor contrast, touch targets, connectivity states, practical language
Consumer products	Product storytelling, discovery, confidence, clear conversion paths
Do not invent users, capabilities, metrics, partners, testimonials, or workflows.
4. Mandatory visual direction workshop
After discovery and before implementation, propose 2–3 distinct directions.

Each direction must differ in more than color. Change the visual concept, composition, typography, shape language, imagery, and motion approach.

For each direction, include:
1. Name and thesis: a memorable name and one-sentence concept.
2. Product fit: why it suits the users, domain, and context.
3. Art direction: editorial, architectural, organic, cinematic, technical, utilitarian, expressive, or another justified approach.
4. Color story: light and dark palettes, dominant surfaces, text, accents, semantic colors, and where strong color appears.
5. Typography: display, heading, body, UI, and data/code roles.
6. Composition: a rough description or text wireframe of the landing page and a key application screen.
7. Visual motifs: custom graphic language, patterns, illustration, diagrams, map treatment, or imagery.
8. Surface and depth: layering, borders, shadows, texture, translucency, and contrast.
9. Component character: buttons, navigation, inputs, panels, tables, cards, and data displays.
10. Motion language: transitions, micro-interactions, signature animation, and reduced-motion behavior.
11. Trade-offs: strengths, risks, and usability considerations.
The proposals must be visually concrete
Do not say only:
- "Modern and clean."
- "Minimal and premium."
- "Beautiful dashboard."
- "Sleek with gradients."
Instead describe what the user will actually see. Example:
Field Atlas: A warm, map-led operations interface. A deep ink-green navigation rail anchors a pale topographic canvas. A large live map occupies the visual center, while a narrow incident timeline and a high-contrast alert strip create a clear operational hierarchy. Condensed technical labels pair with a highly readable sans-serif. Contour-line motifs and restrained terrain textures provide identity without reducing map legibility.

That is a direction. "Green dashboard with cards" is not.
Approval gate
Recommend one direction and explain why, but let the user choose or request a hybrid.

End with a clear approval request. Stop and wait.

No implementation, styling changes, component generation, dependency installation, or page redesign before explicit approval.
5. Design consultation and cursor choice
Ask all material questions in one concise consultation. Do not ask for information already available in the repository or established by this document.

Resolve:
- Selected visual direction or hybrid.
- Primary device priority: desktop, mobile, or equally important.
- Main user journey and primary action.
- Existing brand assets, colors, or typography that must remain.
- Desired information density.
- Domain-specific accessibility, trust, safety, or operational needs.
- Cursor behavior.
- Any visual references the user wants to preserve or avoid.
Cursor behavior: mandatory for every project
Offer options appropriate to the product:
1. Native: operating-system cursor, with polished hover and focus feedback.
2. Subtle branded: a small, restrained custom treatment where it adds value.
3. Context-aware: clear cursor changes for links, draggable areas, selection, and interactive objects.
4. Expressive: a distinctive cursor concept for creative or immersive experiences.
Default recommendation: native or context-aware. Never hide the native cursor without a strong reason. Never compromise precision, accessibility, touch behavior, or usability. Mobile must not depend on hover.

Ask once per project, even if the same choice was made for another project.
6. Color architecture
6.1 Starting palette: light
Token	Starting value	Use
--background	#F5F1E8	Warm page canvas
--surface	#FBF9F4	Main content surface
--surface-raised	#FFFFFF	Elevated elements where appropriate
--surface-muted	#EAE4D9	Secondary regions
--foreground	#242923	Main text
--foreground-muted	#656B62	Supporting text
--border	#DCD5C9	Structure and separation
--accent	#354B3D	Initial accent, adapt per project
--accent-strong	#24372D	Strong emphasis
--focus	#426D91	Keyboard focus
6.2 Starting palette: dark
Token	Starting value	Use
--background	#171A18	Main canvas
--surface	#202622	Main surface
--surface-raised	#2A312B	Elevated surface
--surface-muted	#252C27	Secondary region
--foreground	#F0EEE6	Main text
--foreground-muted	#B2B8AE	Supporting text
--border	#3A443B	Structure and separation
--accent	#A9BFAE	Initial accent, adapt per project
--accent-strong	#C2D2C4	Strong emphasis
--focus	#A9CBE8	Keyboard focus
These are starting tokens only. Each project must tune its own palette to the approved direction and validate contrast.
6.3 Color should have roles
Define:
- Canvas and surface colors.
- Primary and secondary text.
- Borders and separators.
- Brand accent and supporting accents.
- Interactive states.
- Semantic success, warning, danger, info, neutral, and disabled colors.
- Data visualization colors when needed.
Use color to establish hierarchy, not to decorate every component. Do not use semantic colors as random accents. Never communicate status through color alone.
6.4 Theme behavior
Every project must support:
- Light.
- Dark.
- System preference.
- Manual switching.
- Persistence of the user's explicit choice.
- System mode when no explicit preference is set.
- A no-flash initial render where technically practical.
A manual choice takes precedence over system preference. Choosing System restores OS preference tracking.

Use semantic tokens throughout. Do not scatter hard-coded colors across components.
7. Typography and editorial hierarchy
Typography must contribute visibly to the project's personality.

Define roles:
- Display: expressive headlines and major editorial moments.
- Heading: page and section structure.
- Body: readable content.
- UI: labels, controls, navigation, metadata.
- Data / code: metrics, identifiers, logs, and code.
Rules:
- Use a deliberate scale with clear size and weight contrast.
- Combine typefaces only when the pairing has a clear purpose.
- A display serif may add warmth; a technical grotesk may add precision; a condensed face may support operational data. Choose intentionally.
- Use variable fonts where practical.
- Use tabular numerals for aligned metrics.
- Keep functional text readable and avoid ultra-light weights.
- Control line length and paragraph width.
- Avoid defaulting to the same popular font pairing in every project.
- Load fonts efficiently and provide fallback stacks.
Major headings should have character, but never at the expense of clarity.
8. Layout and composition system
8.1 Every screen needs a composition
Do not automatically use a centered max-width column or a three-card row.

Choose a layout grammar based on the content:
- Editorial split.
- Asymmetric grid.
- Full-bleed visual with anchored content.
- Map- or canvas-led workspace.
- Dense operational console.
- Story-led scrolling narrative.
- Modular workspace.
- Timeline or process-led interface.
- Focused single-task flow.
- Data-first analytical layout.
Mix layout patterns within a product where appropriate. Consistency comes from shared tokens and visual language, not identical page structures.
8.2 Establish visual hierarchy
Every screen should have:
- One primary focal point.
- A clear primary action.
- A strong distinction between primary and supporting information.
- A deliberate reading path.
- A rhythm of dense and quiet regions.
- Clear grouping without unnecessary boxes.
8.3 Layering and depth
Use depth deliberately through:
- Tonal surface shifts.
- Fine borders.
- Directional shadows.
- Overlapping elements where composition benefits.
- Background patterns or textures at very low contrast.
- Controlled translucency for overlays or contextual layers.
- Inset surfaces for data and controls.
Avoid applying glass blur to every surface. Glass is a material choice, not a default component style.
8.4 Spacing and shape
Use a consistent 4px/8px-based spacing system. Define project tokens for:
- Micro spacing.
- Control spacing.
- Component padding.
- Section spacing.
- Page gutters.
- Major composition gaps.
Choose a coherent radius scale. Do not make every element a pill or a giant rounded card. Use shape to establish hierarchy.
8.5 Responsive composition
Design separately for small mobile, large mobile, tablet, laptop, and wide desktop. Reconsider navigation, content order, density, tables, maps, charts, and actions. Do not simply shrink the desktop view.
9. Visual signature and art direction
Every project must define a small visual signature: a set of repeatable visual elements that make it recognizable.

Choose 2–4 signature ingredients, for example:
- Topographic contour lines for a geographic operations product.
- Blueprint grids and measurement marks for engineering tools.
- Editorial rules, oversized numerals, and section markers for a research product.
- Organic botanical linework for a care or agriculture product.
- Terminal-inspired metadata and scan-line details for a security product.
- A distinctive map, chart, or data visualization treatment.
- A custom illustration style or photographic art direction.
- A restrained texture or material motif.
The signature must be:
- Relevant to the product.
- Repeated consistently.
- Subtle enough not to interfere with use.
- Implemented as a real design asset or CSS/SVG treatment, not random decoration.
Do not copy the exact visual identity of CareOS Saathi or any reference website. References should inform quality and direction, not produce clones.
10. Component system
Build components that reflect the approved direction.

Potential components:
- Buttons and icon buttons.
- Inputs and form controls.
- Navigation, breadcrumbs, tabs.
- Dialogs, drawers, popovers, tooltips.
- Tables, filters, pagination, lists.
- Panels, cards, alerts, status labels.
- Charts, maps, timelines, visual workspaces.
- Empty, loading, error, success, and disabled states.
Component requirements
- Define primary, secondary, tertiary, destructive, and disabled variants as needed.
- Design hover, focus, pressed, active, loading, success, and error states.
- Maintain consistent icon sizing and stroke weight.
- Use one coherent icon family unless justified.
- Use accessible labels for icon-only controls.
- Ensure touch-friendly hit areas.
- Customize component-library defaults to match the direction.
- Avoid one-off components when a reusable pattern is appropriate.
- Do not make everything a card.
Surface hierarchy
Use different treatments for different roles:
- Canvas: the overall page environment.
- Primary surface: the main work area.
- Raised surface: menus, dialogs, popovers, selected panels.
- Inset surface: inputs, code, filters, or contained data.
- Accent surface: a limited region for emphasis or identity.
Do not give every surface the same background, border, radius, and shadow.
11. High but purposeful motion
Motion intensity is high but purposeful. The product should feel alive and responsive, not like a theme demo.
11.1 Motion roles
Use motion for:
- Spatial continuity between screens.
- Page and section entrances.
- Progressive disclosure.
- Data changes and chart transitions.
- Feedback after actions.
- Dragging and reordering.
- Focus and selection.
- Loading and progress.
- Signature moments that reinforce the product identity.
11.2 Motion catalogue
Select patterns that fit the product:
- Staggered entrance for a meaningful content sequence.
- Shared-element transitions where context should persist.
- Mask or clip reveals for editorial storytelling.
- Subtle parallax only for non-critical decorative layers.
- Animated charts when values or filters change.
- Animated maps when movement conveys real spatial change.
- Spring-based interaction feedback for suitable controls.
- Morphing icons for clear state transitions.
- Expand/collapse with measured height and opacity transitions.
- Skeleton shimmer only when it helps communicate loading.
- Toast and status transitions that do not obstruct the workflow.
- Scroll-linked section transitions for narrative pages.
- Cursor-following effects only when approved and appropriate.
11.3 Timing
Use a consistent motion scale:
- Micro feedback: 100–180ms.
- Standard transitions: 180–300ms.
- Complex transitions: 300–500ms.
- Longer sequences only for deliberate storytelling or onboarding.
Use natural easing. Avoid excessive bounce and dramatic overshoot in serious operational products.
11.4 Motion constraints
- Keep interaction feedback immediate.
- Animate transform and opacity where possible.
- Avoid expensive layout animation across large regions.
- Never delay a critical action for decoration.
- Respect prefers-reduced-motion.
- Provide reduced-motion alternatives.
- Avoid flashing, rapid pulsing, and constant distracting movement.
- Test on lower-powered devices.
12. Imagery, graphics, and data visualization
Imagery
- Use relevant photography, real product imagery, diagrams, or custom illustrations.
- Establish a consistent art direction for image treatment and cropping.
- Use images because they add meaning, not to fill a blank rectangle.
- Do not use random stock photography or generic AI blobs.
- Do not fabricate customers, partners, endorsements, or evidence.
Illustration and graphics
- Use diagrams to explain systems, workflows, relationships, or concepts.
- Prefer custom graphics that express the product's subject.
- Keep line weights, color, texture, and rendering style consistent.
- Avoid meaningless 3D objects, random blobs, and decorative illustrations with no relationship to the product.
Data visualization
- Choose a chart based on the question it answers.
- Label axes, units, time ranges, and legends.
- Use honest scales and accurate values.
- Provide empty and unavailable states.
- Clearly label sample data.
- Never fabricate metrics and present them as real.
- Provide a textual or tabular alternative for important information where practical.
13. Content and interface writing
Write for the user, not for a pitch deck.
- Use specific labels and direct verbs.
- Explain technical language when needed.
- Make errors actionable.
- Make empty states useful.
- Distinguish demo data from live data.
- Avoid filler copy and unsupported claims.
Avoid generic phrases such as:
- "Revolutionizing the future of..."
- "Unlock the power of..."
- "Seamlessly transform..."
- "One-stop solution..."
- "Your all-in-one platform..."
- "Empowering the next generation..."
Describe what the product actually does and why it matters.
14. Accessibility and usability
Accessibility is part of the visual system.
- Use semantic HTML and correct heading hierarchy.
- Support keyboard navigation and visible focus.
- Maintain sufficient contrast in both themes.
- Associate labels, instructions, and errors with form controls.
- Do not rely on color alone.
- Provide accessible names for icon-only controls.
- Use appropriate dialog and landmark semantics.
- Make touch targets comfortably usable.
- Support zoom and text resizing.
- Respect reduced motion.
- Never make hover the only way to access functionality.
- Test key flows with keyboard navigation.
- Consider screen-reader announcements for dynamic status and validation.
Target WCAG 2.2 AA where applicable.
15. Technical implementation standards
Before coding
- Inspect the repository and existing conventions.
- Identify the current framework, routing, styling, components, and dependencies.
- Review existing tokens and theme behavior.
- Identify reusable components and assets.
- Confirm the approved visual direction.
- State any proposed dependencies and why they are needed.
During implementation
- Use tokens for colors, typography, spacing, radius, shadows, and motion.
- Keep components composable and appropriately scoped.
- Prefer existing dependencies when sufficient.
- Preserve routes, API contracts, validation, and business logic.
- Use real application data where available.
- Implement loading, error, empty, success, and disabled states.
- Do not ship fake links or inert controls.
- Do not disguise incomplete functionality with polished visuals.
- Keep console errors and accessibility warnings under control.
This document does not mandate a framework or library. Use the repository's established stack unless a change is justified and approved.
16. Visual quality assurance
Inspect the actual interface after implementation.
Visual audit
- Does it match the approved direction?
- Does it have a recognizable visual signature?
- Is the composition deliberate rather than a generic grid?
- Is there a clear focal point?
- Is the typography expressive and readable?
- Are surfaces and layers visually distinct?
- Is the palette coherent in both themes?
- Are imagery and graphics relevant?
- Is the screen visually rich without becoming noisy?
- Does each screen belong to the same product?
Interaction audit
- Do buttons and links work?
- Do forms validate?
- Are loading, empty, success, and failure states handled?
- Do menus and dialogs behave correctly?
- Are hover, focus, pressed, and disabled states clear?
- Do light, dark, and system themes work?
- Does the manual theme choice persist?
- Does cursor behavior match the user's decision?
- Does reduced motion work?
Responsive audit
Inspect at minimum:
- 360px.
- 390px.
- 768px.
- 1024px.
- 1440px.
Check overflow, clipped content, navigation collisions, table and chart usability, touch targets, dialog sizing, and composition at every width.
Engineering audit
Run available lint, type checks, unit tests, integration tests, build commands, and relevant end-to-end tests. Do not claim a check passed unless it was actually run. Report anything that could not be tested.
17. Definition of done
- [ ] Repository and product discovery completed.
- [ ] 2–3 genuinely distinct visual directions proposed.
- [ ] Directions include screen composition and visual signature, not just colors.
- [ ] User explicitly approved a direction.
- [ ] Material design questions resolved before implementation.
- [ ] Cursor behavior discussed and selected for this project.
- [ ] Light, dark, system, and manual theme behavior work.
- [ ] Project-specific visual identity is present.
- [ ] Major screens have deliberate composition and hierarchy.
- [ ] Motion is purposeful and reduced-motion behavior exists.
- [ ] Responsive layouts inspected.
- [ ] Accessibility considered and tested.
- [ ] Interactive states work.
- [ ] No fake data, fake functionality, or unsupported claims introduced.
- [ ] Existing application behavior preserved.
- [ ] Available quality checks run and reported.
- [ ] Actual rendered pages visually inspected.
18. Required agent response format
Before implementation
Present:
1. Product understanding: audience, problem, workflows, and product maturity.
2. Repository findings: framework, styling, existing assets, and constraints.
3. Visual directions: 2–3 distinct proposals using Section 4.
4. Screen composition: describe how the landing page and one core application screen will look.
5. Visual signature: identify 2–4 project-specific motifs.
6. Recommendation: explain which direction fits best and why.
7. Design questions: collect all material unresolved decisions, including cursor behavior.
8. Approval request: ask the user to choose, combine, or revise.
Then stop and wait.
After approval
Present a concise implementation plan covering:
- Screens and components.
- Design tokens and typography.
- Theme behavior.
- Visual signature and assets.
- Motion patterns.
- Responsive and accessibility considerations.
- Dependencies, if any.
Proceed only within the approved scope. Ask again if a major new design decision becomes necessary.
After implementation
Report:
- What changed.
- Screens and workflows covered.
- Theme and responsive behavior.
- Motion and accessibility behavior.
- Checks actually run and their results.
- Known limitations and remaining work.
Be factual. A page rendering successfully does not automatically make it production-ready.
19. Final principle
Do not make the safest-looking interface. Make the most appropriate, distinctive, and usable interface for the product.

The design should have a point of view. It should use composition, typography, color, depth, imagery, graphics, and motion with intention. It should feel crafted rather than generated.

Warmth is the foundation. Domain identity is the personality. Visual richness gives it presence. Product quality is the standard.