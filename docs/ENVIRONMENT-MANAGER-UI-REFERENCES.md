# Environment Manager: UI references and light/dark (2026-12-16)

Design reference only. It feeds the Penpot prototype (`Lavender / Environment Manager`).
It changes no code; the manager, carabiner and mytop-containers stay with their lanes.

Method: web search of each tool's public docs and pages (links at the end), plus
the Breeze colour files read from the host (`/usr/share/color-schemes/BreezeLight.colors`,
`BreezeDark.colors`). Nothing was installed or run. Where a point comes from memory
and not from a page read, it says so. Earlier, wider research is in the Lavender
project's `design/01-RESEARCH-APPS-LAUNCHER-AND-ENVIRONMENTS.md`; this file only adds
the create flow, the image picker and light/dark.

## 1. How comparable tools do create and manage

| Tool | Create flow | Image / base selection | Manage view | Take | Leave |
| --- | --- | --- | --- | --- | --- |
| GNOME Boxes | `+` opens an assistant; source is a download list, a local ISO, or a URL | "Download an OS" list built from libosinfo: Fedora, Debian, Ubuntu, Windows, openSUSE, CentOS Stream, RHEL (RHEL needs a free developer login; the page sends you there) | Card grid of boxes; a few settings per box | One question to start ("what do you want to run"); the list is data, not hard-coded; an honest detour when a login is needed | Cards hide state and isolation; no depth for people who run many |
| virt-manager | New VM wizard in about five steps, ending in "Customize before install" (from memory) | Pick the install source, then an OS name box searched against libosinfo (from memory) | Manager list with state and sparklines; a details window whose hardware list models the whole VM | The OS search box; "customize before install" as the advanced path; the hardware list as the model | Wizard length; 20 hardware pages as a first view |
| Distrobox / BoxBuddy | Name plus an image from a dropdown; no image customisation in the GUI (a review of an older release) | A fixed dropdown of well-known images | One row per box with open terminal, upgrade, apps, clone, stop, delete, and a CPU/RAM line | Row actions in one place; "apps installed" per box | The fixed dropdown: no search, no custom image, no sense of what a base contains |
| Podman Desktop | "Create a container": from an existing image or a Containerfile; "Pull an image" takes a fully qualified name; the Images page searches registries; private registries are set up once in Settings | A search box over registries plus the local list; pull shows progress | Rail: Containers, Pods, Images, Volumes; per-item tabs (summary, logs, terminal, inspect) | Search first, then pull with visible progress; local and registry results in one list | Developer vocabulary (pods, Containerfile) on the default path |
| Cockpit (earlier research) | One dialog with "Create and run" and "Create and edit"; host limits beside each field | OS box with search | Machines table | The two buttons; limits next to fields | Asking System vs User session first |
| KDE apps (Discover, System Settings, Dolphin) | Task sheets and sidebars, not wizards; Kirigami pages with a header and one primary action | Discover: a search field in the header with category chips | Left list, right detail, the same selection model everywhere | Native patterns (section 2); search as a header field, not a modal | Nothing; this is the look we follow |

### What this means for the create flow (decisions in the prototype)

1. **Intent first, plumbing last.** Step 1 is "What do you want to run?" with a role (Work, Personal, Gaming, Untrusted, Server, Other), as the manager direction (2026-12-05) says. The provider (our containers, libvirt, QEMU, others) is an equal choice under Advanced, never ranked (Mech, 2026-12-12).
2. **A searchable base list is the centre of Create.** One list, one search box with type-ahead, and filter chips by source: Linux, Windows, Android, Appliances, "On this computer", "From a URL or file". Each row shows name, version, size, kind glyph and word (container or VM), and whether it is already on this computer. Rows are data from the daemon, not hard-coded (Boxes and virt-manager both use a data source).
3. **Search behaves like Podman Desktop**: local results first, then registry results, with a pull progress bar when a remote base is chosen. A needed login (like RHEL in Boxes) is a row state, "Needs a sign-in", not a hidden failure.
4. **Two ends of one dialog**: "Create and open" and "Create and review" (Cockpit, virt-manager's customise step). Review opens the plan, not a page of hardware.
5. **Isolation stays visible** (Mech, 2026-12-05): the summary always shows kind, trust level and what the environment can reach, with word plus glyph plus shape, never colour alone.
6. **Environments are infrastructure**: the list groups by role and shows status; launching apps is another surface.

## 2. How KDE Plasma handles light and dark

- **Colour scheme.** A scheme file (`*.colors`) defines colour *sets* per role. Apps read them through `KColorScheme`, or `Kirigami.Theme.colorSet` in QML. Sets: Window (default, chrome), View (content: lists, fields), Button, Selection, Tooltip, Complementary (areas that keep a contrasting scheme, usually dark even in a light theme) and Header (top toolbar and titlebar). Apps use roles (`backgroundColor`, `textColor`, `highlightColor`, `positiveTextColor`...) and never hex. The docs leave the choice of set to the developer.
- **Global Theme.** Breeze Light and Breeze Dark are Global Themes that bundle colour scheme, application style, window decoration, icons and Plasma style. A colour scheme alone cannot switch the icon theme, which is why KDE switches light and dark through Global Themes.
- **Automatic switching.** Since Plasma 6.5 the user can pick a day and a night Global Theme, switched with Night Light times. Open reports say custom times or location can misbehave in some releases, so apps must follow whatever theme is live and re-read it on change, never cache it.
- **Accent.** Plasma lets the user pick an accent colour that recolours Selection and focus (from memory). Apps must use the highlight and focus roles, not a baked-in blue.

### Breeze values read from this host

| Role | Breeze Light | Breeze Dark |
| --- | --- | --- |
| Window background | `#EFF0F1` | `#202326` |
| Window alternate | `#E3E5E7` | `#292C30` |
| View background | `#FFFFFF` | `#141618` |
| View alternate | `#F7F7F7` | `#1D1F22` |
| Button background | `#FCFCFC` | `#292C30` |
| Text | `#232629` | `#FCFCFC` |
| Inactive text | `#707D8A` | `#A1A9B1` |
| Highlight / focus (default accent) | `#3DAEE9` | `#3DAEE9` |
| Text on selection | `#FFFFFF` | `#FCFCFC` |
| Positive | `#27AE60` | `#27AE60` |
| Neutral (warning) | `#F67400` | `#F67400` |
| Negative | `#DA4453` | `#DA4453` |

Not measured: contrast of each pair (text on highlight, inactive text on Window and View in both themes needs a check before sign-off).

### Rules for the prototype

1. Colour by role. The Penpot file defines one token set (`window`, `view`, `button`, `selection`, `text`, `textInactive`, `accent`, `positive`, `neutral`, `negative`) with a Light and a Dark value, and every screen uses only those, so a hex never appears in a layout.
2. Lists and fields sit on View; chrome, sidebars and dialogs on Window, as Dolphin and System Settings do.
3. Status and isolation always carry a glyph and a word; tone colours are secondary.
4. Light and dark are two variants of every screen, made from the same layout. Accent follows the user's choice; the prototype shows the default.
5. The Rainbow group hues from the earlier design system stay a thin bar plus a letter, never text colour.

## 3. Sources

- GNOME help, Create a box: https://help.gnome.org/gnome-boxes/create.html
- GNOME Boxes app page: https://apps.gnome.org/Boxes/
- Fedora Magazine, download an OS in Boxes: https://fedoramagazine.org/download-os-gnome-boxes
- BoxBuddy: https://github.com/dvlv/boxbuddyrs ; review: https://www.linuxlinks.com/boxbuddy-graphical-manager-distrobox/2/
- Podman Desktop, pulling an image: https://podman-desktop.io/docs/containers/images/pulling-an-image
- Fedora Magazine, Podman Desktop: https://fedoramagazine.org/manage-containers-on-fedora-linux-with-podman-desktop/
- KDE developer docs, colours and themes in Kirigami: https://develop.kde.org/docs/getting-started/kirigami/style-colors
- KColorScheme API: https://api.kde.org/frameworks/kcolorscheme/html/classKColorScheme.html
- This Week in Plasma, day/night theme switching: https://blogs.kde.org/2025/08/02/this-week-in-plasma-day/night-theme-switching/
- KDE bug 509885, day/night switching problems: https://bugs.kde.org/show_bug.cgi?id=509885
- Breeze colour files: `/usr/share/color-schemes/BreezeLight.colors` and `BreezeDark.colors` on the host
