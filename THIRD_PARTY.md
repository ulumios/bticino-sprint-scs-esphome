# Licensing scope and third-party notices

Original software, firmware, Python tools (including `pcb/*.py`), documentation and HTML guides are offered under the root [MIT licence](LICENSE). Original hardware design, board geometry, fabrication outputs and hardware renders are offered under [CERN-OHL-P-2.0](pcb/LICENSE). These grants cover only rights held by the Sprint SCS contributors; third-party rights are not relicensed.

## External Phase 2 component — unresolved

`firmware/sprint-scs.yaml` references [r0bb10/ESPHome-SCS-Bridge](https://github.com/r0bb10/ESPHome-SCS-Bridge) at commit `c805790841837e200c9a5e68638790485e8656fb`, requesting `scs_bticino`. Its source is **not bundled** here. The supplied notes report no LICENSE file. The pinned revision could not be retrieved during publication preparation; the accessible repository listing did not establish a licence for it. Availability, interface compatibility and permission to use/redistribute that revision must be confirmed upstream. A public repository alone does not provide an MIT grant. Do not copy this dependency into an MIT-labelled release without resolving its terms.

The local `scs_sniffer` files carry no third-party copyright or licence headers in the supplied snapshot. Their comments cite public SCS reverse-engineering knowledge. No additional bundled external firmware source was identified; this is not proof of the entire private project's authorship history.

## KiCad library data

The board embeds standard KiCad footprints. [KiCad's library licence](https://raw.githubusercontent.com/KiCad/kicad-footprints/master/LICENSE.md) is CC-BY-SA-4.0 with a design exception. The exception permits different licensing for designs and generated files using library data; it does not apply to a redistributed library collection. Standard KiCad footprints are not supplied as a separate library here. Preserve embedded source descriptions and do not infer that this project's hardware licence covers the upstream library itself.

## Local terminal footprint — unresolved

`pcb/lib/Sprint.pretty/KF350-3.5-2P.kicad_mod` identifies geometry derived from a JLC/EasyEDA footprint for LCSC part **C474892**, `CONN-TH_P3.50_KF350-3.5-2P`. The geometry is also embedded in the board and represented in fabrication/renders. No licence or redistribution permission for that source footprint was supplied or verified. The CERN grant does not settle those rights. Clarify permission or independently redraw it from authorised mechanical data before public release; replacing just the standalone file would not remove its embedded copies.

## Other references and assets

- [krahabb/esphome SCS bridge](https://github.com/krahabb/esphome/wiki/scs_bridge): earlier protocol/interface reference; no source files copied into this snapshot were identified.
- [Mat931/esp32-doorbell-bus-interface](https://github.com/Mat931/esp32-doorbell-bus-interface): circuit inspiration for a different intercom bus, not evidence that its hardware is SCS-compatible. No files from that project are bundled here; its licence is not replaced by this project's grant. The extent of any historical design derivation cannot be established from the supplied snapshot alone.
- [ESPHome](https://esphome.io/) and [KiCad](https://www.kicad.org/): build/design dependencies with their own terms; their programs are not distributed here.
- The HTML guides link to Google Fonts (Barlow Condensed, IBM Plex Sans and IBM Plex Mono). No font files are bundled. Fonts load from the external provider if online; local fallback fonts work without the service.
- Component datasheet and package-standard URLs remain in footprint descriptions as technical references. They are not reproduced datasheets or licence grants.

No additional licence headers were found in the supplied software, Gerber/job files, SVGs or local footprint. Copyright notices are not replaced with private identifiers. Product/vendor names and public source handles are retained for technical attribution; private personal and installation identifiers are excluded.

## Hinweise auf Deutsch

Eigene Software und Dokumentation sind MIT-lizenziert, der eigene Hardwareentwurf CERN-OHL-P-2.0; Python-Werkzeuge bleiben auch unter `pcb/` MIT. Für KiCad-Footprints gilt die Bibliothekslizenz mit Entwurfsausnahme. Offen bleiben die Lizenz der externen Sendekomponente am festgelegten Commit und die Weitergaberechte der aus EasyEDA abgeleiteten Klemme einschließlich ihrer eingebetteten Kopien. Die mitgelieferten Quellen belegen außerdem nicht die gesamte Entstehungsgeschichte möglicher Schaltungsableitungen. Diese Fragen sind vor Veröffentlichung zu klären.
