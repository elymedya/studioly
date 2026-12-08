@echo off
echo === Studioly Pro Windows Kurulum Derleyicisi ===
pip install -r requirements.txt
pyinstaller --noconfirm --windowed --icon="assets\studioly_icon.ico" --add-data "assets;assets" --name "Studioly" main.py
echo.
echo Derleme tamamlandi: dist\Studiely_yerine -> dist\Studioly\Studioly.exe
echo Inno Setup ile studioly_installer.iss dosyasini derleyerek Studioly_Setup_v1.0.exe olusturabilirsiniz.
pause
