# NSA Gizli Ağ Kesintisi Brifi — YouTube Haber İçeriği için
**Hazırlanma:** 18 Kasım 2026 (TRT = UTC+3; ABD Doğu ET = UTC-5, TRT = ET+8). Kaynaklar o ana kadar yayımlananlarla sınırlıdır; olay hâlâ gelişiyor.
**Referans:** CNN, "Sources: Highly classified NSA comms network down; What we know" (19:58, 17 Kas 2026). Yalnız herkese açık metadata/altyazı incelendi, video indirilmedi.
**Not:** Tırnak içi Türkçe çeviriler bana aittir (resmî çeviri değil).

> **Ana olay:** 17 Kasım 2026 Salı sabahı ABD Ulusal Güvenlik Ajansı'nın (NSA) çalışanların gizli bilgi paylaştığı iç ağı **"NSA Net" (NSANet)** çöktü ya da ciddi biçimde yavaşladı. NSA bunu "planlı rutin bakım sırasında geçici bozulma" diye açıkladı; yetkililer **siber saldırı kanıtı olmadığını** söyledi.
> **Bağlam:** Kesinti, 6 günde art arda gelen ABD teknoloji arızalarının sonuncusu: Microsoft 365 (12 Kas), FAA ulusal uçuş durdurma (13 Kas), bankalar (16 Kas). Resmî açıklamaların hepsi "güncelleme / yükseltme / eski sistem"; **aralarında bağ olduğuna dair kanıt yok.**

---

## 1) Tek paragraf özet
17 Kasım Salı sabahı NSA'nın gizli iç iletişim ağı çöktü. CNN haberi altı kaynağa dayandırdı; Nextgov da altı kişiyle doğruladı, bunlardan dördü kesintinin "ağdaki bir dizi yazılım yükseltmesiyle" bağlantılı olabileceğini söyledi. CBS'e konuşan iki kaynak "rutin sistem yamalaması"nı işaret etti; WSJ'ye konuşan bir kişi NSA'nın "sistemi yamalamak için yazılımını güncellediğini" söyledi. NSA sözcüsü "planlı rutin bakım sırasında geçici bozulma" yaşandığını, bazı iç sistemlerin etkilendiğini ama "kritik görev yeteneklerinin tamamen çalışır durumda" olduğunu açıkladı. Fort Meade karargâhında çalışanların geliş saatleri kademelendirildi ("Code Gray"), bazı işler diğer NSA tesislerine yönlendirildi. Beyaz Saray sözcüsü siber saldırı kanıtı görmediklerini söyledi. Müttefiklerle (Beş Göz) istihbarat paylaşım sisteminin etkilenmediği, Asya'daki Başkan'a acil istihbaratın ulaşmasının engellenmediği bildirildi. Kesintinin ne kadar sürdüğü ve ne zaman tamamen giderildiği **açıklanmadı**.

## 2) Zaman çizelgesi
| Tarih | Olay | Resmî / aktarılan neden | Kaynak |
|---|---|---|---|
| 24–27 Oca 2000 | NSA karargâh ağı ~72 saat çöktü; yeniden kurulum ~1,5 milyon $ | Sözcü Marti Mercer: virüs ya da Y2K değil. LA Times: Hayden "kapasitesinin sınırında çalışan karmaşık ağda yazılım anomalisi" dedi | [GCN/Route Fifty, 6 Şub 2000](https://www.route-fifty.com/digital-government/2000/02/nsa-puts-system-back-online/277800/), [LA Times via GlobalSecurity](https://www.globalsecurity.org/intell/library/news/2000/03/e20000313nsa.htm) |
| 12 Kas 2026 Per, 16:17 UTC | Microsoft 365 kesintisi (Outlook, Teams, SharePoint…) | Microsoft: kötü niyetli faaliyet belirtisi yok; nihai kök neden raporu **henüz yok** (ön açıklamalar ağ yükseltmesine işaret ediyor) | [CIO](https://www.cio.com/article/4248249/microsoft-struggles-to-get-m365-services-back-online-after-widespread-outage.html), [Fox News](https://www.foxnews.com/us/america-hits-tech-wall-outages-cripple-email-ground-flights-disrupt-major-banks) |
| 13 Kas Cum, ~16:10 UTC | Microsoft olay kaydı kapandı (~24 saat) | — | aynı |
| 13 Kas Cum, ~16:00 ET | FAA ulusal kalkış durdurma; 4 saati aşkın | El Dorado, Arkansas'ta L3Harris'in kurduğu yeni router; bakırdan fibere geçişte aşırı yük. FAA: "4–5 saniyede 1.000 bağlantı denemesi"; 22 bölgesel merkezin 17'sinde kesintili iletişim ve radar | [CNBC](https://www.cnbc.com/2026/11/14/faa-ground-stop-flights-resume-delays.html), [PBS/AP](https://www.pbs.org/newshour/nation/faa-stops-installation-of-routers-it-linked-to-national-ground-stop) |
| 13–15 Kas | İptaller: Cuma 9.000+, Cumartesi ~6.500, Pazar 2.000+ | — | [CNBC](https://www.cnbc.com/2026/11/14/faa-ground-stop-flights-resume-delays.html) (FlightAware) |
| 16 Kas Pzt | Chase, BofA, Wells Fargo müşterileri çevrimiçi bankacılık sorunu bildirdi; United'da bilgisayar sorunu kalkışları durdurdu | Chase: pazartesi yayımlanan yazılım sürümü; kötü niyet belirtisi yok. BofA: sistemler normal | [Fox News](https://www.foxnews.com/us/america-hits-tech-wall-outages-cripple-email-ground-flights-disrupt-major-banks), [JPost/WSJ](https://www.jpost.com/international/article-915216) |
| 17 Kas Sal sabah | **NSA Net çöktü**; Fort Meade'de kademeli geliş | NSA: "planlı rutin bakım sırasında geçici bozulma" | [CBS](https://www.cbsnews.com/news/nsa-network-down-classified-fort-meade/), [Nextgov](https://www.nextgov.com/digital-government/2026/11/classified-nsa-communications-network-down-people-familiar-say/417277/) |
| 17 Kas Sal | FAA yeni Juniper router kurulumlarını durdurdu, mevcutları devre dışı bıraktı; 25 yıllık Cisco routerlarla devam | FAA sözcüsü Ian Gregor (AP) | [PBS/AP](https://www.pbs.org/newshour/nation/faa-stops-installation-of-routers-it-linked-to-national-ground-stop) |

## 3) Rakamlar
| Veri | Değer | Kaynak / not |
|---|---|---|
| NSA kesintisini doğrulayan | 6 kişi | CNN, Nextgov (anonim) |
| Yazılım yükseltmesini işaret eden | 4 kişi | Nextgov (anonim) |
| NSA kesinti süresi | **Bilinmiyor** | açıklanmadı |
| 2000 kesintisi | ~72 saat, ~1,5 milyon $ | GCN 2000 |
| FAA ground stop | 4 saati aşkın | CNBC (Fox: ~15:30–20:15 ET) |
| Etkilenen FAA merkezi | 22'nin 17'si | Duffy (AP) |
| İptaller | Cuma 9.000+, Cmt ~6.500, Pazar 2.000+ | CNBC/FlightAware |
| Planlanan Juniper router | 3.600+, ~400 kurulu | Senato Demokratları (AP), tek taraflı |
| Microsoft 365 kullanıcı tabanı | 430 milyon+ | Microsoft; **etkilenen sayı değil** |
| Microsoft kesinti süresi | ~24 saat | admin kaydı 12 Kas 16:17 – 13 Kas 16:10 UTC |
| CISA'dan ayrılan | ~1.000 kişi (~üçte bir) | [Axios, Haz 2025](https://www.axios.com/2025/06/03/cisa-staff-layoffs-resignations-trump-cuts) |
| Hava trafiği modernizasyon talebi | 50,1 milyar $ (10,1 milyar $ ATC) | Yönetim talebi (AP) |

## 4) Resmî açıklamalar (çeviri bana ait)
- **NSA sözcüsü (CBS, Nextgov):** "temporary degradation during scheduled routine maintenance" → "planlı rutin bakım sırasında geçici bir bozulma"; "mission-critical capabilities remain fully operational" → "kritik görev yetenekleri tamamen çalışır durumda"; altyapı "multiple layers of redundancy" → "çok katmanlı yedeklilik" ile tasarlandı.
- **Beyaz Saray sözcüsü Lauren Bis (Newsmax, CNN aktarımı):** "We see no evidence that this was a cyberattack." → "Bunun bir siber saldırı olduğuna dair hiçbir kanıt görmüyoruz."
- **Ulaştırma Bakanı Sean Duffy:** "We think it was the installation or the router that was the bad actor." → "Kötü aktörün kurulum ya da router olduğunu düşünüyoruz."
- **FAA Başkanı Bryan Bedford (CNBC):** kötü niyet ya da yapay zekâ kaynaklı olduğuna dair "sıfır kanıt".
- **İç Güvenlik Bakanı Markwayne Mullin (Fox News, FAA hakkında):** "yüzde 98 kesinlikle" 50 yıllık bir sistem kaynaklı (Daily Beast aktarımı).
- **HPE/Juniper (AP aktarımı):** "cihaz, kurulumu yapanın yapılandırdığı şekilde çalıştı."
- **Senato Demokratları:** "Arızalanan cihazı belirlemek, neden arızalandığını ortaya koymaz."
- **Beth Sanner, eski ulusal istihbarat direktör yardımcısı (JPost/WSJ aktarımı):** "Siber saldırı en düşük ihtimalli senaryo."
- **2000, NSA sözcüsü Marti Mercer:** kesinti "istihbarat toplamayı etkilemedi ama istihbaratın işlenmesini etkiledi."

## 5) Doğrulanmış / doğrulanmamış / bilinmeyen
**Doğrulanmış:** NSA iç ağında bozulma (NSA kabul etti, planlı bakım sırasında); yetkililere göre siber saldırı kanıtı yok; FAA durdurmasının El Dorado router'ıyla ilişkilendirilmesi; FAA'nın Juniper kurulumlarını durdurması; Microsoft'un kötü niyet görmemesi; Chase'in yazılım sürümünü işaret etmesi.
**Aktarılan, bağımsız doğrulanmamış:** "Code Gray"; işlerin başka tesislere kaydırılması; Beş Göz sisteminin etkilenmemesi; Başkan'a istihbarat akışı; WSJ'deki "yama" ayrıntısı.
**Bilinmeyen:** NSA kesintisinin süresi ve tam dönüş saati; hangi güncellemenin neden olduğu; olaylar arasında bağ (hiçbir resmî kaynak kurmadı); Microsoft'un nihai kök neden raporu; FAA router'ının neden arızalandığı.
**Kaçınılacak:** "siber saldırı" diye sunmak; "yapay zekâ yaptı" demek; olayları birbirine bağlamak; yorumcu görüşlerini gerçek gibi aktarmak.

## 6) Bağlam (dikkatli)
- **NSA:** yabancı sinyal istihbaratı ve siber savunma; karargâh Fort Meade, Maryland ([nsa.gov](https://www.nsa.gov)).
- **Salt Typhoon:** FBI ve CISA Kasım 2024'te Çin bağlantılı aktörlerin ABD telekom şirketlerine sızdığını duyurdu ([CISA ortak açıklama](https://www.cisa.gov/news-events/news/joint-statement-fbi-and-cisa-peoples-republic-china-prc-targeting-commercial-telecommunications)). NSA olayıyla **bağ yok**.
- **İran uyarıları:** 2026 baharında ABD kurumları İran bağlantılı aktörlerin kritik altyapıyı hedeflediği uyarısı yaptı ([Axios, 4 Mar 2026](https://www.axios.com/2026/03/04/iran-cyber-retaliation-risks), [CSIS](https://www.csis.org/analysis/iranian-cyber-threat-us-critical-infrastructure)). NSA olayıyla **bağ yok**.

## 7) Referansın anlatım yapısı (ölçülen)
CNN yayını 20 dakikalık canlı panel: muhabir girişi (0:00) → eski istihbarat yetkilisi (2:08) → askeri/terör uzmanı (5:28) → "açıklanamayan arızalar dizisi" (8:20) → eski CISA direktörü (10:01) → hükümet hazırlığı (14:33). Konuşma hızı 166 kelime/dk, konuşma süresinin %98'i; kanca ilk cümlede. Görsel stil link üzerinden ölçülemedi.
