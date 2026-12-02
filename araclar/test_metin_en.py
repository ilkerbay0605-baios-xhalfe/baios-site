"""km-074 denetim Ş1: EN ana sayfa görünür metni kaynağa sabitli (``veri/ana_en.json`` OKUNMAZ).

Beklenen dizgiler baios ``kimlik_patron_doldurur_2026_12_02.md`` P-3 «İngilizce paralel metinler» bileşen
satırlarından (PD P-3 «<Bileşen>»; ayna f28056e4 ``site_2026_12_01/``), ``bes_baslik_yerlesim_2026_12_02.md``
ve TEYİT'li sıfırdan-mı metninden (posta 51c0bc24; baios-site 3ee63c6 ``icerik/en/index.md``) bu dosyaya elle
sabitlendi. P-3'te birebir olmayan satırlar baios onayıyla (posta 86bb8ff5, satır notu) sabit. Karşılaştırma bölüm
bölüm, belge sırasıyla TAM eşitlik (``metin_parca``). Ayrıca onaylı gizlilik/taşındı satırları ve «harness» sayımı.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from metin_parca import parcalar
from test_site_donusu import _sayfa
from test_uret import cikti  # noqa: F401 (pytest fikstürü adıyla kaydedilir)

SAYFA = "en/index.html"
BEKLENEN: dict[str, list[str]] = {
    "bas": [
        # <title> = h1 + « — Baios» üretici kalıbı; description/og = PD P-3 BaslikBlogu h1 + p; og:image:alt
        # = PD P-3 «SosyalGorsel alt»
        "Writing fast is easy. Keeping it from breaking is the work. — Baios",
        "@description=Code is produced fast now. The hard part is software that still runs months later and whose "
        "every claim can be checked. The Baios factory built this order while developing its own product and uses it "
        "every day.",
        "@og:description=Code is produced fast now. The hard part is software that still runs months later and whose "
        "every claim can be checked. The Baios factory built this order while developing its own product and uses it "
        "every day.", "@og:title=Writing fast is easy. Keeping it from breaking is the work.",
        "@og:image:alt=Baios logo, the slogan \"Order first. Speed follows.\" and the one-line definition",
    ],
    "atla": [
        # atlama bağlantısı: kaynak yok (A12)
        "Skip to content",  # baios onayı 86bb8ff5 B#12 uygun
    ],
    "ustbant": [
        # PD P-3 «UstBant» (menü · «TR» · «Early access list»); aria-label'lar kaynakta yok (A13-A15)
        "@aria-label=Baios, top of page", "@aria-label=Sections",  # baios onayı 86bb8ff5 B#13, B#14 uygun
        "Problem", "Order", "Cycle", "Proof", "Trust", "Xhalfe",
        "@aria-label=Türkçe", "TR",  # baios onayı 86bb8ff5 B#15 uygun
        "Early access list",
    ],
    "baslik": [
        # PD P-3 «BaslikBlogu» (üst, h1, p, kanıt satırları, CTA'lar = «Mailto konu satırları») · h3 =
        # bes_baslik_yerlesim
        "the Baios factory", "Writing fast is easy. Keeping it from breaking is the work.",
        "Code is produced fast now. The hard part is software that still runs months later and whose every claim can "
        "be checked. The Baios factory built this order while developing its own product and uses it every day.",
        "What is Baios?", "Expert roles, a six-phase cycle, one pass/fail gate",
        "source: role files and cycle process document", "Setup in another team", "[TARGET]", "Early access list",
        "Let's build it together",
    ],
    "sorun": [
        # PD P-3 «SorunBlogu» (h2, p, P-1 satırları + «source: cycle history ledger»); üst = P-3 UstBant menü adı
        "Problem", "Speed arrived. Durability did not follow on its own.",
        "Code is produced fast now. The hard part is keeping software from breaking for months and keeping its "
        "claims checkable.",
        "A capability list and the code that ran it drifted apart without notice; the gap showed only when a single "
        "source of truth was set up and counted.", "source: cycle history ledger",
        "The tests had memorised the old count; the list changed and the tests stayed green, so nobody heard the "
        "break.", "source: cycle history ledger",
        "A new step type was added to the flow but the branch that runs it was never written; the \"unknown type\" "
        "error was caught on the fifth drift of the same kind.", "source: cycle history ledger",
    ],
    "duzen": [
        # PD P-3 «RolListesi» (dt/dd ayrımında açıklamanın ilk harfi büyük) · h3 = bes_baslik_yerlesim
        # · sıfırdan-mı = TEYİT (posta 51c0bc24; 3ee63c6 icerik/en/index.md) · PD P-3 «KontrolMerkezi»
        "Order", "The work is not left to a single assistant.",  # baios onayı 86bb8ff5 A#1 uygun (DS yapısı)
        "Why use the Baios factory?",
        # baios onayı 86bb8ff5 A#2 uygun
        "Expert roles, each within its own limit of authority, work in a six-phase cycle.",
        "source: role files",  # baios onayı 86bb8ff5 A#3 uygun
        "Patron",
        "Opens the work, calls the roles in turn, the single place of decision; writes no code.", "Product Manager",
        "Decides what comes first and what is out of scope.", "Project Manager",
        "Watches the roadmap and component health; no part is left unmaintained.", "System Architect",
        "Decides where a new part sits before code is written.", "Impact Analyst",
        "Measures, with evidence and before code, what a change will break.", "Change Management Specialist",
        "Writes a plan with acceptance criteria, confined to one vertical slice, and guards the scope.", "Developer",
        "Writes the code for the plan and its test.", "UX Developer",
        "Writes the interface, the flow and the text the user sees.", "Test Engineer",
        "Finds test gaps, missing test classes and flaky tests.", "Audit",
        "Evaluates finished work independently on five axes; reports to management, not to the producer, and has no "
        "authority to change.", "Researcher",
        "Verifies external sources layer by layer and labels each finding fact, inference or speculation.",
        "Incident Manager", "Evaluates user feedback and failures and starts the next cycle.", "Content Owner",
        "Drafts every text on the site and in outside channels; does not publish.",
        # baios onayı 86bb8ff5 A#6 birebir P-3 «Rol: cümle» (dt/dd ayrımında «each» → «Each», öteki rollerle aynı)
        "Domain Analysts (six product areas)",
        "Each is the expert business analyst of one product area, for deep dives and impact assessment.",
        "Build a harness from scratch, or use Baios",
        "the set of rules and gates that run AI coding tools in order",  # baios onayı 86bb8ff5 çelişki 1
        "AI coding tools give you the foundation. Building the order of rules, roles, audit and continuity on top "
        "of them is a separate job.",  # baios onayı 86bb8ff5 çelişki 2: TEYİT revize («strong» çıktı)
        "Baios built this order while developing Xhalfe, and uses it: automatic checks before every record, closing "
        "gates, a shift handover file, cumulative expertise notebooks for each role. A team that builds from scratch "
        "walks this path through its own experience.", "Target:",
        "a team that uses the Baios factory starting from a tested order.",
        "With the Baios Control Center you manage all your infrastructure and environments with ease",
        "A component of the Baios factory, installed in your environment together with it. It watches and manages "
        "your production environment and the related infrastructure: the health of every environment is measured, "
        "the suggestion comes to you, the decision stays with you. It never writes to any repository on its own.",
        "The Baios company does not watch your Control Center remotely.",
        "Watching several projects from one Control Center", "[TARGET]",
    ],
    "dongu": [
        # PD P-3 «DonguSemasi» (üst, h2, p, etiket, altı faz, kapı); faz 2 rolü kaynakta yok (A4)
        "Cycle", "Six phases, one pass/fail gate.",
        "The end of every phase is written to the ledger; a missing phase locks the next one.",
        "source: cycle process document", "1", "Analysis", "Impact Analyst", "Root of the problem and the facts.",
        "2", "Impact analysis", "Impact Analyst",  # baios onayı 86bb8ff5 A#4 uygun
        "Pre-code blast area: tests, documents, risks.", "3", "Plan",
        "Change Management Specialist", "Scope and acceptance criteria.", "4", "Build", "Developer",
        "UX Developer for the interface.", "5", "Test", "Test Engineer",
        "Happy path, edge cases, error path, end to end.", "6", "Review", "Audit",
        "Independent evaluation, record and closure.", "One pass/fail gate",
        "The gate stands at the sixth phase, at closure: if any mandatory check is not green, the cycle cannot close.",
        "A short form of the same gate runs by itself before every commit; if a rule is broken, the work is not "
        "recorded.",
    ],
    "kanit": [
        # PD P-3 «KanitSatirlari» (üst, h2, p, 1-12 cümle + etiket, not); 12. kaynak etiketi kaynakta yok (A5)
        "Proof", "Every claim has its source beside it.",
        "A sentence whose source cannot be shown is marked as a target.",
        "The work is not left to a single assistant; expert roles, each within its own limit of authority, work in a "
        "six-phase cycle.", "source: role files and cycle process document",
        "Rules do not stay on paper, they are bound to code; if a rule is broken, the work is not recorded.",
        "source: closure gate script and pre-commit hooks", "Every closure passes through a single pass/fail gate.",
        "source: cycle process document §6b",
        "When a rule is written, it is also broken on purpose to check that the gate really turns red.",
        "source: rule reference §P40",
        "The independent audit role reports to management, not to the producing role; it has no authority to change.",
        "source: audit role file",
        "\"Code exists\" and \"runs live\" are kept apart; work without live proof does not count as done.",
        "source: rule reference §V16 and closure evidence documents",
        "Every role keeps a cumulative expertise ledger; a lesson learned is carried into the next cycle.",
        "source: role expertise directories",
        "The Baios factory built this order while developing its own product and lives it every day.",
        "source: cycle history ledger",
        "You can set up the Baios factory in your own project. No separate install package yet; write to us for "
        "early access.", "[TARGET]", "The Baios factory works with more than one coding tool.", "[TARGET]",
        "Watch several projects from one Control Center.", "[TARGET]",
        "Xhalfe runs with a local model on your own machine.",
        "source: opening protocol document, rule 7 (P9)", "[TARGET]",  # baios onayı 86bb8ff5 A#5 uygun
        "Documents are shown on request during early access: baios@baios.dev",
    ],
    "guven": [
        # PD P-3 «GuvenBlogu» (üst, h2, güven cümlesi, not, «Privacy page»)
        "Trust", "Baios has no server.",
        "The Baios factory and Xhalfe run in your environment; Baios has no server. The channels you set up carry "
        "your data to that provider with your own key. Baios is responsible only for the data that arises when you "
        "visit this site and when you contact us.",
        "The Control Center is installed in your environment too. The Baios company does not watch your Control "
        "Center remotely.", "Privacy page",
    ],
    "xhalfe": [
        # PD P-3 «ReferansSeridi» (üst, güçlü cümle, metin, bağlantı); logo alt = marka adı
        "@alt=Xhalfe", "Reference project built with Baios",
        "Xhalfe, a semantic shell independent of the language model.",
        "Developed on the Baios factory. This is where the order described on this page runs every day.",
        "See the development record",
    ],
    "iletisim": [
        # PD P-3 «IletisimBlogu» (h2, iki kart + CTA, adres, güven cümlesi + «Privacy») · h3 + metin =
        # bes_baslik_yerlesim
        "Contact", "How do you set up Baios?",
        "The Baios factory is in early access; there is no separate install package yet. Join the early access list, "
        "or let's build it together.", "Early access list",
        "The Baios factory is not yet distributed as a separate install package. One e-mail is enough to hear when "
        "it is ready.", "Early access list", "Let's build it together",
        "For the developer and the small team that will set up their own development order. The order lives in your "
        "repository; we build it together.", "Let's build it together", "baios@baios.dev",
        "The Baios factory and Xhalfe run in your environment; Baios has no server. The channels you set up carry "
        "your data to that provider with your own key. Baios is responsible only for the data that arises when you "
        "visit this site and when you contact us.", "Privacy",
    ],
    "altbilgi": [
        # slogan = PD P-3 «Hazır olanlar» · «Privacy» = P-3 IletisimBlogu bağlantı etiketi
        "Order first. Speed follows.", "Baios · 2026 ·", "Privacy",  # baios onayı 86bb8ff5 B#16 uygun
    ],
}


@pytest.mark.parametrize("bolum", list(BEKLENEN))
def test_ana_sayfa_metni(cikti: Path, bolum: str) -> None:
    """Bölümün görünür metni (öznitelikler dahil) belge sırasıyla beklenenle aynı."""
    assert parcalar(_sayfa(cikti, SAYFA)).get(bolum) == BEKLENEN[bolum]


def test_bolum_listesi_tam(cikti: Path) -> None:
    """Sabitlenmemiş bölüm kalmaz: sayfadaki bölümler = beklenen bölümler (aynı sıra)."""
    assert list(parcalar(_sayfa(cikti, SAYFA))) == list(BEKLENEN)


@pytest.mark.parametrize("sayfa, metin", [
    # baios onayı 86bb8ff5 A#7 uygun (P-2 «Veri sorumlusu» paragrafının tam çevirisi)
    ("en/privacy/index.html", "When you install the Baios factory or Xhalfe in your own environment, you are the "
                              "controller of the data processed there; Baios does not access this data."),
    ("en/privacy/index.html", "Address: Gaziantep, Türkiye."),  # A#8 uygun (KARARLAR 524); yeri test_site_hukuk
    ("gizlilik/index.html", "Adres: Gaziantep, Türkiye."),  # A#9 uygun
    ("gizlilik.html", "Bu sayfa taşındı"),  # B#17 uygun
    ("en/gizlilik.html", "This page has moved"),  # B#18 uygun
])
def test_onayli_satir_sayfada(cikti: Path, sayfa: str, metin: str) -> None:
    """Ana sayfa dışındaki baios onaylı satırlar kendi sayfasında görünür."""
    parca = [p for liste in parcalar(_sayfa(cikti, sayfa)).values() for p in liste]
    assert metin in parca or metin in " ".join(parca)


@pytest.mark.parametrize("sayfa", ["index.html", "en/index.html"])
def test_harness_dil_basina_bir_kez(cikti: Path, sayfa: str) -> None:
    """baios onayı 86bb8ff5 çelişki 1: açıklama alt satırı «harness» sözcüğünü tekrar etmez (görünür metinde 1)."""
    gorunur = " ".join(p for b, liste in parcalar(_sayfa(cikti, sayfa)).items() if b != "bas" for p in liste)
    assert gorunur.lower().count("harness") == 1
