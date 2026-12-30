# ROADMAP.md — release lines

Plan confirmed by Filip: 2026-12-24

> Vydání jdou po linkách. Každé vydání má jednu tému; issue, které do témy nepatří, jde do další linky. PR cílí do release větve své linky, nikdy do `main`. Vlastní soubor product manager a každá změna jde přes PR.
>
> Linky se vedou jen tři: vydaná, aktuální, další. Zbytek backlogu linku nedostává — čeká v issues, dokud se jeho řada nedostane. Pořadí úkolů dávají labely issues: plán jsou issues s labelem `planned`, pořadí (value + advantage + trust) ÷ scope (viz [AGENTS.md](AGENTS.md#planning-what-gets-worked-on-next)). Milestony plán nenesou. Roadmap drží tvary vydání, ne frontu úkolů — proto tu není pořadí ani skóre.

## Vydaná linka — Čitelnost a vizuál

Téma: web se čte dobře na každém rozlišení, nic nepřetéká a slova se nelámou. Obsah je v `main`, listopad až prosinec 2026.

- PR #134: nový řádek v odstavci se zobrazí jako zlom
- PR #135: sloupce patičky dostatečně široké pro nadpisy
- PR #136: písmo na mobilech neklesne pod čitelnou velikost

Opravu #68 (vizuální chyby patičky a homepage) přinesl PR #142. Otevře se nová vizuální linka, až se nasbírá další vizuální práce.

## Aktuální linka — Editor bez zrád

Téma: editor v `/admin/` zvládne běžnou editaci bez znalosti repozitáře. Větev: `release/0.1`, vystřižená z `main`. Linka se uzavřela 2026-12-22, když přistál #74. Obsah je hotový a čeká na vydání.

- Issue #74: Sveltia neumí editovat pages, jen čtyři kolekce (hotovo, PR #140)
- Issue #64: hlavička se dá tiše rozbít a projeví se to až v CMS (hotovo, PR #139)
- Issue #141: titulky a popisy s dvojtečkou se na webu vykreslují s uvozovkami (Sveltia zapíše hodnotu do uvozovek, Pelican je neodstraní; hotovo, PR #146)

## Další linka — Viditelnost ve vyhledávačích a pro AI

Téma: Google a LLM vidí web tak, jak ho píšeme. Větev: `release/0.2`, vystřižená z `main` 2026-12-19. Linka běží souběžně s linkou 0.1 (rozhodl Filip 2026-12-19). Po vydání linky 0.1 se `main` slije do `release/0.2`.

- Issue #88: LLM mirror pokrývá jen českou polovinu webu (hotovo: PR #144, sloučeno do `release/0.2` 2026-12-19)
- Issue #83: zdvojený titulek homepage v Googlu (hotovo, PR #149)
- Issue #152: automat na vydání může vydat dvakrát naráz nebo z jiné větve než `main`. Oprava mimo téma, zařazená do linky, aby vydání 0.2 už běželo na opraveném automatu (rozhodl Filip 2026-12-24). Začne, až se `main` s vydáním 0.1.0 slije do `release/0.2`, protože `release.yml` přichází s PR #153.

## Co čeká bez linky

Čeká v issues, dokud nedorazí fakt, rozhodnutí nebo triáž:

- Issue #40 + PR #82 (draft): Mastodon a ActivityPub, čeká na účet na instanci
- Issue #106: maratón, kam posílat fotky od účastníků
- Issue #80: tělo článku je jen raw text, obrázky a styl se nevkládají. Přesunuto z linky 0.1. Linku dostane, až Filip udělá ruční test v živém editoru a rozhodne o vlastních komponentách editoru.
- Issue #32: migrace CSS na Tailwind (odložené)
- Issue #114: vzor z generátoru na pozadí stránek (bez skóre, netříděné)

## Generátor (vlastní repozitář)

Generátor grafiky vydává samostatně ve [filipaldi/brnosaires-generator](https://github.com/filipaldi/brnosaires-generator). Vydání 0.1.0 (Schedule Poster) tam čeká na slovo. Produktem webu se dotýká přes issue #114.
