# 🧹 Yolun Başındaki Yazılımcı — Disk Temizleyici

15 yaşında bir yazılımcı adayı olarak geliştirdiğim, **güvenli disk temizleme** aracı.
Format atmadan gigabaytlarca yer açmak için.

📺 **YouTube:** [Yolun Başındaki Yazılımcı](https://www.youtube.com/@yolunba%C5%9F%C4%B1ndakiyaz%C4%B1l%C4%B1mc%C4%B1)

## ✨ Özellikler

- 🖥️ **Güvenli temizlik** — Sadece bilinen kalıntıları (temp, cache, Windows.old, vb.) siler
- 🛡️ **Kişisel dosyalar korunur** — Belgeler, Masaüstü, Resimler, İndirilenler **asla** silinmez
- 💾 **Disk seçimi** — C:, D: vb. hangi diskte çalışacağını seç
- 📊 **Önizleme** — Silmeden önce ne kadar yer açılacağını gör
- 📁 **Büyük dosya bulucu** — 100MB+ dosyaları listeler, sen seçersin
- 🎨 **Koyu tema** — Göz yormaz

## 🚀 Kurulum

```bash
git clone https://github.com/yolunbasindakiyazilimci/disk-temizleyici.git
cd disk-temizleyici
python main.py
```

Python 3.8+ gerekli. Ekstra paket yok (tkinter dahili).

## 🛡️ Güvenlik

Bu uygulama **asla** şu klasörlere dokunmaz:
- `Belgeler`, `Masaüstü`, `Resimler`, `Videolar`, `Müzik`, `İndirilenler`
- `Windows`, `Program Files`, `System Volume Information`

Sadece şu kalıntıları temizler:
- Windows Temp, %TEMP%
- Tarayıcı önbelleği (Chrome, Edge)
- Windows.old (eski Windows kurulumu)
- Küçük resim önbelleği
- Windows Update kalıntıları
- Çökme dökümleri (Minidump)
- Prefetch

Büyük dosya silme tamamen **kullanıcı seçimi** ile yapılır.

## 📝 Lisans

MIT License — özgürce kullan, değiştir, paylaş.

## 👤 Geliştirici

**Yolun Başındaki Yazılımcı** — 15 yaşında, sıfırdan yazılım öğrenen biri.
- GitHub: [@yolunbasindakiyazilimci](https://github.com/yolunbasindakiyazilimci)
- YouTube: [Yolun Başındaki Yazılımcı](https://www.youtube.com/@yolunba%C5%9F%C4%B1ndakiyaz%C4%B1l%C4%B1mc%C4%B1)
PYEOF
echo "done"