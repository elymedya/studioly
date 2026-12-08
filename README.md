# Studioly Pro v1.0 (Windows Kurulum Paketi)

**Studioly**, 1'den 8'e kadar kamera ve mikrofonu otomatik algılayan, kamera-mikrofon eşleştirmesi yapan, özel arka plan görseli değiştirebilen, lokal renk filtreleri sunan ve **YouTube / Instagram / TikTok** için hem **16:9 yatay** hem **9:16 dikey** canlı yayın + eşzamanlı MP4/EDL montaj üreten ticari stüdyo yazılımıdır.

## Doğrudan Çalıştırma (Geliştirici Modu)
1. Python 3.10+ kurun ve sistem PATH'ine `ffmpeg.exe` ekleyin.
2. `pip install -r requirements.txt`
3. `python main.py`

## Windows İçin Tek Tık Kurulum (`Studioly_Setup_v1.0.exe`) Oluşturma
1. Windows bilgisayarınızda `build_windows.bat` dosyasına çift tıklayın (`dist\Studioly\Studioly.exe` üretir).
2. [Inno Setup](https://jrsoftware.org/isinfo.php) ile `studioly_installer.iss` dosyasını derleyin; müşterilerinize doğrudan indir-kur-çalıştır şeklinde dağıtabileceğiniz `Studioly_Setup_v1.0.exe` dosyası oluşacaktır.
