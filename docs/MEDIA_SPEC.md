Donegal Townlands: Media Specification

Status: Agreed principles; library, referencing and source collections implemented 2026-12-18. Other metadata and CDN decisions remain open.
Date: 2026-12-12
Parent documents: "CLAUDE.md", "docs/ASSISTANT_GUIDE.md", "docs/DATA_ARCHITECTURE.md"

1. Purpose

Define how published media is organised and used across the Donegal Townlands project.

Media is research material as well as presentation material. An image may be used in several stories, and its relevance may extend beyond the townland or family through which it was first encountered. The media approach must allow those connections to develop without making assets dependent on a particular presentation.

This specification establishes the principles for storing, referencing and describing media. It does not prescribe a complete catalogue, metadata schema or processing system.

2. Core principles

1. One stable identity. A published asset has one canonical location and URL, regardless of how many stories or pages use it.
2. Research before presentation. An asset is not owned by the story in which it first appears. Stories use research material; they do not define its identity.
3. Organise by meaningful ownership or provenance. The media library should reflect the subject, collection or source to which an asset belongs, not the pages that happen to display it.
4. Allow reuse. The same asset can be referenced by multiple townlands, families, people or stories without making duplicate publication copies.
5. Keep the system proportionate. Prefer simple, explicit arrangements over universal manifests, mandatory processing pipelines or infrastructure designed for a much larger operation.
6. Keep future options open. Do not impose a fixed association model or metadata format before actual research needs justify it.

3. Separation of material

The project distinguishes three broad locations:

- "data/source/" holds acquired source material in its original form, with relevant acquisition records and licence information.
- "data/research/" holds working material, annotations, intermediate files and research outputs that are not yet publication assets.
- "docs/media/" is the canonical library of media intended for publication.

An asset may move through these stages. The published version may be an original file where suitable, or a prepared derivative where required for quality, accessibility, size or licence conditions. The source and working material remain in their appropriate locations.

4. Published media library

"docs/media/" is a static, project-specific media library. It acts like a small CDN: assets are placed there once and referenced directly by their stable paths.

An illustrative organisation is:

docs/
  media/
    townlands/
      cullionboy/
      clogher/
      drumminin/
    parishes/
      tawnawilly/
    sources/
      griffiths/

This is an example, not a mandatory or exhaustive taxonomy. Directories should express useful subject ownership or provenance. They should not mirror story structure or create separate copies for each use.

For example, the Tawnawilly register cover belongs with Tawnawilly parish material even when it appears in stories for many townlands. A photograph of a person may be relevant to several places and families; its location should not have to change as those associations develop.

5. Referencing and reuse

Stories and other site content should reference the canonical asset in "docs/media/" directly.

- Reusing an asset must not create another publication copy.
- A story may supply information needed for that particular use, such as its caption or display role.
- Moving or renaming an asset should be a deliberate change, with all references updated.
- Generated story data may contain references to media, but the build should not create redundant copies of published assets.

The media library is maintained as project content, not treated as disposable build output.

6. Finished and derived media

The library may contain photographs, historical images, scans, maps, overlays, annotated images, diagrams and other finished visual material.

Some assets are produced through specialist research or preparation. Those processes may have their own working files, scripts and validation. They do not need to be forced into a common media pipeline. Once an output has been reviewed and is ready for publication, it can be placed in "docs/media/" and referenced like any other asset.

For example, the finished Lough map overlay is a publication asset; its source sketch, tracing and other working material remain in the research/source areas.

Preparation is determined by the needs of the particular asset. There is no universal requirement for dimensions, format, cropping or conversion. Original material should not be altered where licence conditions or research integrity require it to remain unchanged.

7. Metadata, research context and presentation

Metadata should help place media in its research context and preserve useful information as the project develops. The metadata approach is intentionally not fixed by this specification.

Three concerns should be kept conceptually distinct:

7.1 The asset

Information that describes the media itself may include its source, archive or collection reference, creator, rights or licence, date, and any preparation or alteration. These facts should not have to be repeated every time the asset is used.

7.2 Research context

An asset may be associated with people, families, places, dates, events, sources or other research subjects. These associations can be added as evidence and research develop. An asset may have several associations, and should not be restricted to the townland or story where it first appeared.

Start with a simple description of what is known. Add associations when they are useful and supported. Do not require a complete set of links or a fixed metadata schema for every asset.

7.3 Presentation context

A particular use of an asset may need its own caption, alternative text, display role or explanatory wording. These details can vary by context and should not be confused with the asset's underlying identity or provenance.

The project has not yet chosen a universal metadata format, catalogue or manifest. Those decisions should be made in response to demonstrated research and presentation needs, not anticipated use cases.

Whatever metadata arrangement is used, source provenance and applicable rights, licence and attribution conditions must be preserved and respected.

8. Build and maintenance

- "docs/media/" is maintained source content for the published site.
- Builds should reference assets at their canonical paths rather than copy them into page- or townland-specific directories.
- A build must not silently delete, replace or reorganise media assets.
- Asset additions, replacements, moves and removals are deliberate content changes.
- Any generated data that refers to media must use the stable published paths.

9. Implementation (2026-12-18)

- Published images are in "docs/media/", filed by subject or provenance: "townlands/<name>/" for photographs of a townland or its families, "parishes/<name>/" (the Tawnawilly register cover), "sources/griffiths/" and "sources/census-1926/".
- A use of an image is a row in "townlands/<name>/media/media.csv". Its "file" column is the image's path inside "docs/media/", for example "parishes/tawnawilly/register-cover.jpg". The other columns (slot, family, caption, alt, date and so on) are that use's presentation context. The asset and the use are separate, so the same path can appear in the sheets of several townlands.
- The story player reads "media/<path>" next to "docs/story.html". Nothing is copied. "tools/build.py" and "tools/build_story.py" no longer write media, and "shared_media/" and "docs/shared/" are gone.
- "tools/media.py" (run by "tools/validate.py") checks that each row's file exists in the library, warns about images in "docs/media/townlands/<name>/" that no row uses, and reports the library's size.
- The 1926 census form images are made once by "tools/census_form_images.py build" into "docs/media/sources/census-1926/" and committed. The build only references them, and the tool does not replace an existing image without "--force".
- Not changed: the optional CDN address in "townlands/media_config.json" still replaces "media/" in page addresses, and the Druminnin Lough overlay is still copied from "townlands/druminnin/overlay/" to "docs/druminnin/overlay/" by the story build. Moving it into the library is a separate decision.

9.1 Source collections

Images that belong to a source are described by the folder they are filed in. Each folder "docs/media/sources/<collection>/" holds:

- "source.json": what the collection is. It gives the scope ("griffiths", "census", "civil", "register"), the source text, an optional credit key from "tools/credits.py", an optional default year, and optionally a "filename" pattern with "caption", "alt" and "reference" templates.
- "media.csv": one row per image. "file" is the name inside the folder, "townlands" lists the townland slugs that show it, separated by ";", and the other columns (caption, alt, reference, date, year, focus) describe the image. A row may state its own scope, source or credit to override the folder's.

A "register" collection ("tawnawilly-register") holds one cropped image for each entry of a parish register, named "baptism-<row_id>.jpg" or "marriage-<row_id>.jpg" in lower case. Its "townlands" may be left empty: the story finds the image by the entry and shows it as the second page of that entry's transcription, with the NLI licence credit. A card that tells several baptisms lists the children, and each opens its own entry.

A townland page shows the rows that name it. One page of a book therefore serves several townlands with one row. A source image no longer has a row in any townland's own "media.csv".

Adding a source image:

1. Put the image in its collection folder. For a pattern-based collection, name it so the pattern fits, for example "griffiths-donegal-p096-ballydevitt+cullionboy.jpg" (parish, page, then the townlands joined by +).
2. Run "python tools/media_scan.py" (or with "--dry-run" first). It appends a row for each new image with the caption, alt text and reference filled from the templates, and prints which stories to rebuild.
3. Rebuild those stories with "python tools/build_story.py <townland>".

The scan reports an image whose name does not fit the pattern or names no existing townland, and leaves it alone. It only appends rows. Census forms have no filename pattern: "tools/census_form_images.py" makes their images and rows from the preserved originals. "tools/validate.py" checks each collection (profile, row files, townland slugs, duplicates) and warns about an image with no row.

9a. Scope and deferred decisions

This specification does not define:

- the acquisition process for source material;
- the research methods used to create or interpret media;
- the technical workflow for specialist derived products;
- a universal metadata schema, media catalogue or association database;
- a CDN provider, upload service or image transformation service;
- the presentation design of individual stories.

These matters can be addressed separately when there is a concrete need. The guiding test is whether a proposed addition solves a real project problem without unnecessarily constraining future research.
