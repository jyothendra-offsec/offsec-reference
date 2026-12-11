# Frontend audit and design direction

The Python generator renders Markdown into Jinja templates for the landing page, articles and category overviews, search results, and the 404 page. The shared shell supplies navigation, the footer, and the search dialog. CSS tokens feed the component stylesheets. Small scripts handle keyboard search, drawer focus, section tracking, and copying code.

The old landing page gave the headline, introductory prose, and directory similar visual weight. Its homepage category loop required an index page, so several newer domains appeared only in the sidebar. Articles already had accessible landmarks, labelled overflow regions, and reliable deep links. Their visual hierarchy needed more space between context, body, and related reading.

The redesign uses graphite surfaces, periwinkle interactive accents, a large system display face, and a dedicated monochrome reading layer. The landing page introduces two paths immediately, then offers search, the full domain directory, certification tracks, and recent changes. A CSS line pattern gives the hero depth. The article, search and error views share the same surface and border treatments. Native links and the existing focus and reduced-motion rules carry through the redesign.
