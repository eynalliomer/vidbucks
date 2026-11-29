# Yayın hazırlığı: Claude ile video edit

## A. Yayından önce: temiz bir Claude Code kurulumu

### 1. Gerekenler (bir kere)
- **Claude Code**: masaüstü uygulaması (Code sekmesi) ya da terminal (`npm i -g @anthropic-ai/claude-code`).
- **Node 20+, ffmpeg, Python 3.10–3.12**. Eksik olanı Vidbucks kurulumu kendisi kurar.
- **Ücretsiz stok anahtarı** (2. ve 3. video için şart): pexels.com/api ve pixabay.com/api/docs. Anahtarı yayından önce al, sohbete yapıştır; Claude bunu `doctor.mjs --set` ile kaydeder.

### 2. Repolar (sırasıyla)
| # | Repo | Ne işe yarar | Komut |
|---|------|-------------|-------|
| 1 | **Vidbucks** (senin repon) | Bütün akış: referans analizi, stickman, stok medya, infografik, ses, SFX, kalite kapıları | `git clone https://github.com/eynalliomer/vidbucks` |
| 2 | **Remotion agent skills** | Claude'un Remotion (React ile video) yazmayı bilmesi | `npx skills add remotion-dev/skills` (kurulum bunu kendisi yapar) |
| 3 | **Remotion** | Videoyu kodla çizen motor | Vidbucks içinde `core/` altında hazır gelir (`npm install`) |
| 4 | **Ses motoru** (açık kaynak) | Seslendirme: Kokoro / Piper / Chatterbox / OmniVoice | Kurulumda Claude sana hangisini istediğini sorar |
| 5 | **Whisper** | Sesteki kelimelerin zamanı, altyazı, senkron | Kurulumda gelir |
| 6 | (isteğe bağlı) **Miro eklentisi** | Akış şeması | `claude plugin install miro@claude-plugins-official`, sonra `/mcp` ile giriş |

### 3. Kurulum (5 adım)
```bash
git clone https://github.com/eynalliomer/vidbucks
cd vidbucks
node scripts/setup.mjs
```
Sonra klasörü Claude Code'da aç ve şunu yaz:
> **Vidbucks'ı kur.**

Claude eksikleri kurar, bir ses testi ve bir smoke test yapar, sonunda "hazır, referans videonu gönder" der. Türkçe seslendirme isteyeceksen kurulumda bunu söyle; Claude ses motorunu buna göre seçer. Seçtiği motorun Türkçeyi ne kadar iyi okuduğunu ses testinde kendi kulağınla dinle.

---

## B. Yayından önce üreteceğin 4 video (her biri 15–20 sn)

Her birini **ayrı bir sohbette** başlat; aynı sohbette olursa birinin kararları ötekine karışır. Prompt'ları olduğu gibi yapıştırabilirsin. Konuları kendine göre değiştir.

### Video 1: Stickman konsepti
> 18 saniyelik dikey (9:16) bir stickman videosu yap. Konu: "Neden sabah ilk iş telefona bakmamalısın". Türkçe seslendirme, beyaz zemin, siyah çizgi stickman, her 3 saniyede yeni bir sahne, önemli kelimelerde ses efekti. Önce senaryoyu ve 10 saniyelik ses örneğini göster, ben onaylayınca render al.

Göstereceğin şey: senaryo → ses örneği → onay → sahneler → render → kalite raporu.

### Video 2: Stok medya ile hikâye anlatımı
> 20 saniyelik yatay (16:9) bir hikâye videosu yap: "Bir balıkçının şafak vakti denize açılması". Sadece lisanslı stok video ve görsel kullan (Pexels / Pixabay / Wikimedia), kaynakları credits dosyasına yaz. Sakin bir anlatıcı sesi, yumuşak geçişler, ortam sesleri ve hafif müzik. Kurgu ses ritmine otursun.

Göstereceğin şey: Claude'un kendi bulduğu stok klipler, `credits.json`, sesin kurguyu yönetmesi.

### Video 3: Güncel konu, infografik ve gerçek görüntü
> Bu haftanın gündeminden bir teknoloji haberini seç (kaynağını göster), 20 saniyelik dikey bir haber kısa videosu yap. Gerçek stok görüntüler + cümleye göre değişen infografikler (sayı, harita, grafik), her görsel değişiminde ses efekti, altyazılar. Rakam uydurma, her rakamın kaynağı olsun. Sonunda kalite kapısını çalıştır.

Göstereceğin şey: araştırma → kaynaklı senaryo → cümleye göre değişen görsel → SFX → `quality_gate` sonucu.

### Video 4: ChatGPT görselleri + Claude sesi ve kurgusu
**Önce ChatGPT'de** (30–40 görsel, hepsi aynı tarzda). Şu prompt ile başla:
> Bana aynı görsel tarzda, numaralı 35 görsel üret. Konu: "Bir kahve çekirdeğinin tarladan fincana yolculuğu". Tarz: sıcak tonlu, sinematik, 9:16 dikey, yazı yok, insan yüzü yok. Her görsel bir sonraki adımı anlatsın.

Görselleri `01.png … 35.png` diye bir klasöre indir. **Sonra Claude Code'da:**
> `~/Desktop/kahve` klasöründe 35 görsel var, sırası dosya adında. Bunlarla 20 saniyelik dikey bir video yap: kısa bir Türkçe anlatım yaz ve seslendir, görselleri sese göre kes, her görsele hafif kamera hareketi (zoom/pan) ver, geçişler değişsin, uygun yerlere ses efekti koy.

Göstereceğin şey: Claude'un görselleri "görüp" sıralaması, metni yazması, sesi üretmesi ve kurguyu sese oturtması.

> Not: 35 görsel 20 saniyede saniyede ~2 kesim demek; hızlı bir montaj olur. Daha sakin bir tempo istersen Claude en iyi 12–15 görseli seçer, bunu da yayında söyleyebilirsin.

---

## C. Miro akış şeması (yayındaki sıra)

Hedef kitle: hiç bilmeyen de var, çok iyi bilen de. Her kutuda **tek cümlelik basit anlatım** + altında **ileri seviye için küçük not**.

1. **Claude.ai mi, Claude Code mu? Farkları ne?**
   - Claude.ai: tarayıcıda/uygulamada sohbet. Yazı, fikir, görsel analiz. Dosyalarına ve bilgisayarına dokunmaz.
   - Claude Code: bilgisayarında çalışan ajan. Dosya açar, kod yazar, komut çalıştırır, video render eder.
   - Basit benzetme: Claude.ai **danışman**, Claude Code **ekibe katılmış editör**.
   - İleri not: skills, plugin'ler, MCP bağlantıları (Miro, YouTube…), hook'lar, alt ajanlar.
2. **Editi yaptıran ne? GitHub skill'leri? Mantık?**
   - Claude videoyu "kesmiyor", **kodla çiziyor**: Remotion (React) + ffmpeg.
   - Skill = Claude'a verilen **kullanma kılavuzu** (GitHub'dan bir komutla kurulur).
   - Akış: referans → ölçüm → plan → ses → sahneler → render → kalite kontrol → teslim.
   - İleri not: kalite kapıları (ses seviyesi, ekrandaki yazı, senkron), referansla karşılaştırma.
3. **Hangi Claude modelleri? Örnekleri inceleme ve açıklama**
   - Haiku 5.5: hızlı ve ucuz, basit işler.
   - Sonnet 5.5: günlük iş atı, kod ve kurgu.
   - Opus 5.5: en derin düşünme, karmaşık planlama.
   - Fable 5.2: model ailesinin diğer üyesi; yayında kısaca göster.
   - Ardından 4 video: stickman → stok hikâye → infografik haber → ChatGPT görselleri + Claude kurgusu.
4. **Kapanış: Bu yayından çıkarılması gerekenler**
   - Video yapmak için editör programı bilmen gerekmiyor, **ne istediğini net söylemen** yeter.
   - Kurulum bir kere; sonra her video bir cümleyle başlar.
   - Telif kuralları: lisanslı medya, kaynak gösterme, başkasının videosunu indirmeme.
   - Ücretsiz kısım (Remotion, ffmpeg, açık kaynak ses) ve ücretli kısım (Claude aboneliği).
