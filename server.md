電源管理サーバー 手動セットアップ手順書 (Windows側)
CommanderからWindows PCをシャットダウン/スリープさせるための「Power Controller」を、Windowsに直接インストールして自動起動させる手順です。 SSHを使わず、Windowsの実機操作で行います。

1. 準備するもの
Golang (Go言語): Windowsにインストールされている必要があります。
まだの場合は Go公式サイト からダウンロードしてインストールしてください。
Git Bash または PowerShell
2. ソースコードのビルド
Windows上のPowerShellまたはコマンドプロンプトで、ソースコードがあるディレクトリ (windows-power-controller フォルダ) に移動し、以下のコマンドを実行します。

# main.go があるディレクトリに移動してから
go build -o power-controller.exe main.go
成功すると、同じ場所に power-controller.exe が生成されます。

3. ファイルの配置
作成された .exe ファイルと 
config.json
 (もしあれば) を、恒久的な場所に移動します。 例: C:\Tools\PowerController\

エクスプローラーで C:\Tools\PowerController フォルダを作成。
power-controller.exe をそこにコピー。
もし 
config.json
 を使っている場合は一緒にコピー（今回は環境変数やデフォルト設定で動くなら不要）。
4. ファイアウォールの許可
外部 (Commander) からのアクセス (ポート 8080) を許可します。 PowerShell を「管理者として実行」し、以下のコマンドを入力します：

New-NetFirewallRule -DisplayName "Power Controller Web Server" -Direction Inbound -LocalPort 8080 -Protocol TCP -Action Allow
5. タスクスケジューラへの登録 (自動起動設定)
PC起動時に、ログインしていなくても自動的に実行されるように設定します。 管理者権限の PowerShell で以下を実行します：

# 実行ファイルのパスは実際の場所に合わせて書き換えてください
$ExePath = "C:\Tools\PowerController\power-controller.exe"
$TaskName = "PowerController"
schtasks /create /tn $TaskName /tr $ExePath /sc onstart /ru SYSTEM /rl HIGHEST
/sc onstart: システム起動時に実行
/ru SYSTEM: ユーザーログインに関わらず、システムアカウントで実行
6. 動作確認
PCを再起動します。
Windowsにログインせずに、Commander (スマホ等) から「スリープ」ボタンを押して反応するか確認します。