[Version]
Class=IExpress
SEDVersion=3

[Options]
PackagePurpose=InstallApp
ShowInstallProgress=1
CloseWindowTitle=TRKPTVPLAYER Kurulum Sihirbazi
CompressionCab=HIGH
InstallPrompt=TRKPTVPLAYER uygulamasını kurmak istiyor musunuz?
DisplayLicense=
FinishMessage=Kurulum başarıyla tamamlandı!
TargetName=C:\Users\ERDEM EV\Desktop\TRKPTVPLAYER_Kurulum.exe
FriendlyName=TRKPTVPLAYER Kurulum
AppLaunched=cmd.exe /c Kurulum_Online.bat
PostInstallCmd=<None>
AdminOnly=1
SourceFiles=SourceFiles

[SourceFiles]
SourceFiles0=C:\Users\ERDEM EV\AndroidStudioProjects\TRKPTVPLAYER\

[SourceFiles0]
%1%=Kurulum_Online.bat
%1%=install_online.ps1
%1%=icon.ico
