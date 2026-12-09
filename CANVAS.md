# CANVAS.md — Brnos Aires

> Produktové plátno webu brnosaires.com ve tvaru lean canvas. Vlastní ho product manager a každá změna jde přes PR. Před každým produktovým rozhodnutím si ho přečti (spolu s [ROADMAP.md](ROADMAP.md)).

## Problém

1. Tanečníci v Brně se o milongách a kurzech dozvídají náhodně. Informace jsou roztříštěné po sociálních sítích, webech škol a ústním podáním.
2. Kdo chce tancovat a neví s kým začít, nemá kde najít svoji první milongu.
3. Školy a lektoři nemají místo, které by jejich termíny našlo v Google na dotazy jako „milonga Brno“.
4. Zahraniční tanečníci hledají anglicky informace o brněnském tangu a o maratónu.

## Existující alternativy

- Facebook události a skupiny. Nikdo je systematicky nevyhledává, cizinci je nečtou a archiv mizí s účtem.
- Weby jednotlivých škol a DJů. Každý ukazuje jen svoje akce, nikdo celý kalendář.
- Ústní podání na milongách. Funguje, kdo nedorazí, neví nic.

## Segmenty

- Brněnští tanečníci. Hlavní čtenář kalendáře.
- Nováčci. Hledají, kam jít na první milongu.
- Návštěvníci z okolí (Vídeň, Praha) a zahraniční účastníci maratónu. Čtou anglický mirror `/en/`.
- Lektoři a školy. Doplňují obsah přes `/admin/`. Jsou zároveň nabídka i uživatelé.
- Filip. Vlastník, editor a rozhodující.

## Raní uživatelé

Jádro brněnské milongové komunity okolo akcí, které Brnos Aires samo provozuje: Milonga u Draka, Tango & Pizza, neolongy, maratón.

## Unikátní hodnota

Jediné místo, kde je celý brněnský tango kalendář: akce, lektoři a školy na sebe navázané, česky i anglicky, s možností odebírat si kalendář. Kompletnost je závazek, který se plní průběžně, ne danost, kterou někdo drží.

## Řešení

Statický web na Pelicanu: kalendář s `.ics` feedy, huby pravidelných sérií, profily lektorů a škol, anglický mirror `/en/`, SEO a strukturovaná data pro vyhledávače a LLM, CMS pro editory, publikace na Nostru. Vizuální identitu dělá druhý produkt: [generátor grafiky](https://github.com/filipaldi/brnosaires-generator) z písma Brnos Aires.

## Kanály

Web a vyhledávače (SEO), odběry kalendáře `.ics`, sociální sítě (Nostr hotovo, Mastodon čeká na účet), taneční komunita na milongách.

## Klíčoví partneři

- Lektoři a školy. Dodávají termíny. Bez jejich ochoty podat termín kalendář ztrácí pokrytí, a pokrytí je hlavní hodnota. Největší riziko produktu.
- DJové a organizátoři milong. Stejně.
- Pořadatelé sérií (TangoLab Štěky a další).

## Klíčové metriky

- Pokrytí: kolik brněnských tango akcí, které se skutečně konají, je na webu.
- Počet odběrů `.ics` feedů.
- Pozice v Google na „milonga Brno“ a příbuzné dotazy.
- Návštěvnost: měření zatím neexistuje. Otevřená položka.

## Náklady

Hosting GitHub Pages a Actions stojí nic. Doména je roční paušál. Hlavní náklad jsou lidé: editoři a agenti píší obsah a kód.

## Příjmy

Web sám je bezplatný komunitní kanál. Příjem projektu jsou vstupné na akce, které Brnos Aires samo pořádá (maratón, koncertní milongy). Čísla drží pořadatel, nepatří do repozitáře.

## Nevýhodná výhoda

Lidé z tango prostředí, ne agentura: důvěra komunity, ze které obsah přichází. Vlastní typografie s generátorem grafiky. Vlastní obsahový proces (CMS, agenti, testy), který kompletní kalendář udrží.

## Rizika

- Jednoosobní projekt. Editor, správce i rozhodující je jeden člověk. Pojistkou jsou dokumenty v repozitáři (AGENTS.md, docs/) a agenti, kteří podle nich pracují.
- Pokrytí závisí na ochotě škol a organizátorů termíny podat.

## Otevřené otázky

1. Není měření návštěvnosti. Bez něj nevíme, jestli kanál funguje.
2. Nepojmenované: růst pokrytí akcí, nebo kvalita pro stávající tanečníky.
