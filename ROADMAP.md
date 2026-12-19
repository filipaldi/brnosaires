# ROADMAP.md — release lines

Plan confirmed by Filip: 2026-12-18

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

Téma: editor v `/admin/` zvládne běžnou editaci bez znalosti repozitáře. Větev: `release/0.1`, vystřižená z `main`. Linka se uzavře, až přistane #74. Issue #80 je blocked a jeho přesun do jiné linky navrhne PM zvlášť.

- Issue #74: Sveltia neumí editovat pages, jen čtyři kolekce
- Issue #64: hlavička se dá tiše rozbít a projeví se to až v CMS (hotovo, PR #139)
- Issue #141: titulky a popisy s dvojtečkou se na webu vykreslují s uvozovkami (Sveltia zapíše hodnotu do uvozovek, Pelican je neodstraní)
- Issue #80: tělo článku je jen raw text, obrázky a styl se nevkládají (blocked, čeká na pojmenovanou skutečnost)

## Další linka — Viditelnost ve vyhledávačích a pro AI

Téma: Google a LLM vidí web tak, jak ho píšeme. Větev: `release/0.2`, vystřižená z `main` 2026-12-19. Linka běží souběžně s linkou 0.1 (rozhodl Filip 2026-12-19). Po vydání linky 0.1 se `main` slije do `release/0.2`.

- Issue #88: LLM mirror pokrývá jen českou polovinu webu (hotovo: PR #144, sloučeno do `release/0.2` 2026-12-19)
- Issue #83: zdvojený titulek homepage v Googlu (blocked, čeká na samostatné slovo ke startu)

## Co čeká bez linky

Čeká v issues, dokud nedorazí fakt, rozhodnutí nebo triáž:

- Issue #40 + PR #82 (draft): Mastodon a ActivityPub, čeká na účet na instanci
- Issue #106: maratón, kam posílat fotky od účastníků
- Issue #32: migrace CSS na Tailwind (odložené)
- Issue #114: vzor z generátoru na pozadí stránek (bez skóre, netříděné)

## Generátor (vlastní repozitář)

Generátor grafiky vydává samostatně ve [filipaldi/brnosaires-generator](https://github.com/filipaldi/brnosaires-generator). Otevřený PR #28 (Schedule Poster místo Programme plagátu) tam čeká na slovo. Produktem webu se dotýká přes issue #114.
