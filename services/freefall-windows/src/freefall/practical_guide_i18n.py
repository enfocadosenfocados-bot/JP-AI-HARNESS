"""ANDROMEDA OS — Multilingual Practical Guide Engine (7 languages: ES/EN/PT/FR/DE/ZH/JA).

Serves the interactive Practical User Guide inside the desktop harness and via
GET /guide/manual?lang=<es|en|pt|fr|de|zh|ja> (automatically following the global
platform language from platform_preferences.get_language()).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .platform_preferences import get_platform_language as get_language, normalize_platform_lang as normalize_language

DOCS_DIR = Path(__file__).resolve().parent / "docs"
ES_FULL_MD_PATH = DOCS_DIR / "guia_practica_es.md"

SUPPORTED_LANGS = ("es", "en", "pt", "fr", "de", "zh", "ja")

UI_STRINGS: dict[str, dict[str, str]] = {
    "es": {
        "title": "Guía Práctica de ANDROMEDA OS",
        "subtitle": "Manual paso a paso con ejemplos reales para las 55 herramientas, 9 comandos slash y todos los módulos",
        "searchPlaceholder": "Buscar módulo, comando /slash, herramienta o pregunta FAQ...",
        "allSections": "Todas las secciones",
        "faqTab": "FAQ (10)",
        "toolsTab": "55 Herramientas",
        "benchmarkTab": "Benchmark (6)",
        "stepsLabel": "Cómo usarlo paso a paso",
        "examplesLabel": "Ejemplos reales (copiar y pegar)",
        "expectedLabel": "Resultado esperado",
        "proTipLabel": "Consejo Pro",
        "copy": "Copiar",
        "copied": "¡Copiado!",
        "openModule": "Abrir módulo",
        "downloadMd": "Descargar Guía (.md)",
        "fullViewToggle": "Ver guía completa Markdown",
        "structuredViewToggle": "Ver guía interactiva",
        "noResults": "No se encontraron coincidencias para tu búsqueda.",
        "slashBadge": "9 Comandos Power Slash",
        "faqTitle": "Preguntas Frecuentes y Solución de Problemas (FAQ)",
        "toolsTitle": "Índice de las 55 Herramientas del Guía Maestro Omni",
    },
    "en": {
        "title": "ANDROMEDA OS Practical Guide",
        "subtitle": "Step-by-step handbook with real-world examples for all 55 tools, 9 slash commands, and every module",
        "searchPlaceholder": "Search module, /slash command, tool, or FAQ...",
        "allSections": "All sections",
        "faqTab": "FAQ (10)",
        "toolsTab": "55 Tools",
        "benchmarkTab": "Benchmark (6)",
        "stepsLabel": "Step-by-step workflow",
        "examplesLabel": "Real examples (copy & paste)",
        "expectedLabel": "Expected output",
        "proTipLabel": "Pro Tip",
        "copy": "Copy",
        "copied": "Copied!",
        "openModule": "Open module",
        "downloadMd": "Download Guide (.md)",
        "fullViewToggle": "View full Markdown guide",
        "structuredViewToggle": "View interactive guide",
        "noResults": "No matching sections or FAQs found.",
        "slashBadge": "9 Power Slash Commands",
        "faqTitle": "Frequently Asked Questions & Troubleshooting (FAQ)",
        "toolsTitle": "Master Guide Omni — 55 Connected Tools Index",
    },
    "pt": {
        "title": "Guia Prático do ANDROMEDA OS",
        "subtitle": "Manual passo a passo com exemplos reais para as 55 ferramentas, 9 comandos slash e todos os módulos",
        "searchPlaceholder": "Pesquisar módulo, comando /slash, ferramenta ou FAQ...",
        "allSections": "Todas as seções",
        "faqTab": "FAQ (10)",
        "toolsTab": "55 Ferramentas",
        "benchmarkTab": "Benchmark (6)",
        "stepsLabel": "Como usar passo a passo",
        "examplesLabel": "Exemplos reais (copiar e colar)",
        "expectedLabel": "Resultado esperado",
        "proTipLabel": "Dica Pro",
        "copy": "Copiar",
        "copied": "Copiado!",
        "openModule": "Abrir módulo",
        "downloadMd": "Baixar Guia (.md)",
        "fullViewToggle": "Ver guia completo Markdown",
        "structuredViewToggle": "Ver guia interativo",
        "noResults": "Nenhum resultado encontrado para sua busca.",
        "slashBadge": "9 Comandos Power Slash",
        "faqTitle": "Perguntas Frequentes e Solução de Problemas (FAQ)",
        "toolsTitle": "Índice das 55 Ferramentas do Guia Mestre Omni",
    },
    "fr": {
        "title": "Guide Pratique ANDROMEDA OS",
        "subtitle": "Manuel étape par étape avec exemples concrets pour les 55 outils, 9 commandes slash et tous les modules",
        "searchPlaceholder": "Rechercher un module, une commande /slash, un outil ou la FAQ...",
        "allSections": "Toutes les sections",
        "faqTab": "FAQ (10)",
        "toolsTab": "55 Outils",
        "benchmarkTab": "Benchmark (6)",
        "stepsLabel": "Mode d'emploi étape par étape",
        "examplesLabel": "Exemples réels (copier-coller)",
        "expectedLabel": "Résultat attendu",
        "proTipLabel": "Astuce Pro",
        "copy": "Copier",
        "copied": "Copié !",
        "openModule": "Ouvrir le module",
        "downloadMd": "Télécharger le Guide (.md)",
        "fullViewToggle": "Voir le Markdown complet",
        "structuredViewToggle": "Vue interactive",
        "noResults": "Aucun résultat trouvé pour votre recherche.",
        "slashBadge": "9 Commandes Power Slash",
        "faqTitle": "Foire aux Questions et Dépannage (FAQ)",
        "toolsTitle": "Index des 55 Outils du Guide Maître Omni",
    },
    "de": {
        "title": "ANDROMEDA OS Praxisleitfaden",
        "subtitle": "Schritt-für-Schritt-Handbuch mit Praxisbeispielen für alle 55 Werkzeuge, 9 Slash-Befehle und Module",
        "searchPlaceholder": "Modul, /slash-Befehl, Werkzeug oder FAQ suchen...",
        "allSections": "Alle Abschnitte",
        "faqTab": "FAQ (10)",
        "toolsTab": "55 Werkzeuge",
        "benchmarkTab": "Benchmark (6)",
        "stepsLabel": "Schritt-für-Schritt-Anleitung",
        "examplesLabel": "Praxisbeispiele (Kopieren & Einfügen)",
        "expectedLabel": "Erwartetes Ergebnis",
        "proTipLabel": "Profi-Tipp",
        "copy": "Kopieren",
        "copied": "Kopiert!",
        "openModule": "Modul öffnen",
        "downloadMd": "Leitfaden herunterladen (.md)",
        "fullViewToggle": "Vollständiges Markdown anzeigen",
        "structuredViewToggle": "Interaktive Ansicht",
        "noResults": "Keine Treffer für Ihre Suche gefunden.",
        "slashBadge": "9 Power-Slash-Befehle",
        "faqTitle": "Häufig gestellte Fragen & Fehlerbehebung (FAQ)",
        "toolsTitle": "Übersicht der 55 Master-Guide-Werkzeuge",
    },
    "zh": {
        "title": "ANDROMEDA OS 实用指南",
        "subtitle": "包含 55 个工具、9 个斜杠命令及全部模块的逐步实战手册与真实示例",
        "searchPlaceholder": "搜索模块、/slash 命令、工具或常见问题...",
        "allSections": "全部章节",
        "faqTab": "常见问题 (10)",
        "toolsTab": "55 个工具",
        "benchmarkTab": "Benchmark (6)",
        "stepsLabel": "操作步骤",
        "examplesLabel": "实战示例（一键复制）",
        "expectedLabel": "预期结果",
        "proTipLabel": "专家提示",
        "copy": "复制",
        "copied": "已复制！",
        "openModule": "打开模块",
        "downloadMd": "下载指南 (.md)",
        "fullViewToggle": "查看完整 Markdown",
        "structuredViewToggle": "查看交互指南",
        "noResults": "未找到匹配的内容。",
        "slashBadge": "9 个强力斜杠命令",
        "faqTitle": "常见问题与故障排除 (FAQ)",
        "toolsTitle": "大师指南 Omni 全部 55 个工具索引",
    },
    "ja": {
        "title": "ANDROMEDA OS 実践ガイド",
        "subtitle": "55個のツール、9個のスラッシュコマンド、全モジュールの手順と実践例を網羅した公式ハンドブック",
        "searchPlaceholder": "モジュール、/slashコマンド、ツール、FAQを検索...",
        "allSections": "すべての章",
        "faqTab": "FAQ (10)",
        "toolsTab": "55ツール",
        "benchmarkTab": "Benchmark (6)",
        "stepsLabel": "ステップバイステップ手順",
        "examplesLabel": "実践例（コピー＆ペースト）",
        "expectedLabel": "期待される結果",
        "proTipLabel": "プロのヒント",
        "copy": "コピー",
        "copied": "コピー完了！",
        "openModule": "モジュールを開く",
        "downloadMd": "ガイドをダウンロード (.md)",
        "fullViewToggle": "完全版Markdownを表示",
        "structuredViewToggle": "インタラクティブ表示",
        "noResults": "一致する項目が見つかりませんでした。",
        "slashBadge": "9個のパワースラッシュコマンド",
        "faqTitle": "よくある質問とトラブルシューティング (FAQ)",
        "toolsTitle": "マスターガイド Omni 全55ツール一覧",
    },
}


# 10 Official FAQs localized across all 7 languages
FAQS_I18N: dict[str, list[dict[str, str]]] = {
    "es": [
        {
            "q": '1. Windows SmartScreen muestra "Windows protegió su PC" al abrir el .exe. ¿Es seguro?',
            "a": "Sí. Es un aviso habitual de Windows para instaladores recientes descargados directamente. Asegúrate de bajarlo solo desde https://andromeda-os.com/download, pulsa Más información y luego Ejecutar de todas formas.",
        },
        {
            "q": "2. En macOS dice que no se puede verificar el desarrollador.",
            "a": "Haz clic derecho en ANDROMEDA OS dentro de Aplicaciones → Abrir → Abrir. Si persiste, usa Ajustes del Sistema → Privacidad y seguridad → Abrir de todos modos.",
        },
        {
            "q": "3. En Linux el .AppImage no abre al hacer doble clic.",
            "a": "Ejecuta chmod +x ANDROMEDA-OS-2.1.8.AppImage && ./ANDROMEDA-OS-2.1.8.AppImage. Si falta FUSE, instala libfuse2t64 (Ubuntu 24.04) o ejecuta con --appimage-extract-and-run.",
        },
        {
            "q": "4. No me llegó el correo con mi licencia ANDR-... o el Magic Link.",
            "a": "Revisa carpetas de Spam, Promociones o Correo no deseado. También puedes ir a https://andromeda-os.com/portal, ingresar tu correo de compra y pedir un enlace mágico nuevo al instante.",
        },
        {
            "q": '5. Dice "Device seat limit reached" al activar mi licencia.',
            "a": "Cada plan tiene un límite de equipos simultáneos (Community: 1, Pro: 2, Cloud: 3, Agency: 5, sub-licencia CLIENT: 2). Entra a https://andromeda-os.com/portal, revoca el dispositivo que ya no uses y vuelve a pulsar Activar Licencia.",
        },
        {
            "q": "6. ¿Qué pasa si mi instancia Cloud 24/7 aparece como sleeping?",
            "a": "Es el comportamiento normal de ahorro Sandstorm Auto-Sleep tras 30 minutos sin tráfico. No perdiste ningún archivo ni memoria: en cuanto abras la app, la PWA móvil o envíes un mensaje a tu bot, Auto-Wake la despierta automáticamente. También puedes reiniciarla desde /portal.",
        },
        {
            "q": "7. No tengo GPU dedicada ni mucha RAM. ¿Igual puedo usar ANDROMEDA OS?",
            "a": "¡Sí! Selecciona freellmapi/auto-free (0 MB de descarga, $0) en OpenModel & Ollama, o usa un modelo local ligero como huihui_ai/qwen2.5-abliterate:3b (2.0 GB, mínimo 4 GB RAM). Y el navegador Blood Browser consume solo ~29 MB RAM.",
        },
        {
            "q": "8. Cyber Lab rechazó una solicitud con error HTTP 400.",
            "a": "La compuerta ética bloquea solicitudes ofensivas sin autorización explícita. Reformula tu misión en alcance defensivo / AppSec / auditoría autorizada y marca Confirmo alcance autorizado al crear equipos.",
        },
        {
            "q": "9. ¿Cómo revocar el acceso si conecté Cursor, n8n o Python al OpenAI Gateway?",
            "a": "Ve a MCP & APIs, revoca la API Key correspondiente y cualquier cliente que la intente usar recibirá HTTP 401 de inmediato.",
        },
        {
            "q": "10. ¿Dónde encuentro políticas legales, changelog, soporte y contacto?",
            "a": "Todo está publicado en https://andromeda-os.com: /changelog, /contact, /security, /privacy, /terms, /refunds, /acceptable-use, /about y /careers.",
        },
    ],
    "en": [
        {
            "q": '1. Windows SmartScreen shows "Windows protected your PC" when opening the .exe. Is it safe?',
            "a": "Yes. This is standard Windows behavior for newly released direct-download installers. Make sure you downloaded it only from https://andromeda-os.com/download, click More info, and then Run anyway.",
        },
        {
            "q": "2. macOS says the developer cannot be verified.",
            "a": "Right-click ANDROMEDA OS inside Applications → Open → Open. If the notice persists, go to System Settings → Privacy & Security → Open Anyway.",
        },
        {
            "q": "3. On Linux, the .AppImage does not launch on double-click.",
            "a": "Run chmod +x ANDROMEDA-OS-2.1.8.AppImage && ./ANDROMEDA-OS-2.1.8.AppImage. If FUSE is missing, install libfuse2t64 (Ubuntu 24.04) or launch with --appimage-extract-and-run.",
        },
        {
            "q": "4. I did not receive the email with my ANDR-... license or Magic Link.",
            "a": "Check Spam, Promotions, or Junk folders. You can also visit https://andromeda-os.com/portal, enter your purchase email, and request a fresh Magic Link instantly.",
        },
        {
            "q": '5. It says "Device seat limit reached" when activating my license.',
            "a": "Each tier has a simultaneous device cap (Community: 1, Pro: 2, Cloud: 3, Agency: 5, CLIENT sub-license: 2). Open https://andromeda-os.com/portal, revoke an unused device, and click Activate License again.",
        },
        {
            "q": "6. What happens if my 24/7 Cloud instance shows as sleeping?",
            "a": "That is normal Sandstorm Auto-Sleep after 30 minutes of inactivity. Zero files or memory are lost: the moment you open the desktop app, mobile PWA, or message your bot, Auto-Wake starts it automatically. You can also restart it from /portal.",
        },
        {
            "q": "7. I do not have a dedicated GPU or lots of RAM. Can I still use ANDROMEDA OS?",
            "a": "Yes! Pick freellmapi/auto-free (0 MB download, $0) in OpenModel & Ollama, or use a compact local model like huihui_ai/qwen2.5-abliterate:3b (2.0 GB, 4 GB RAM min). Blood Browser uses only ~29 MB RAM.",
        },
        {
            "q": "8. Cyber Lab rejected a request with HTTP 400.",
            "a": "The ethical safety gate blocks unauthorized offensive requests. Reframe your mission around defensive security, AppSec, or authorized auditing and check Confirm authorized scope when creating teams.",
        },
        {
            "q": "9. How do I revoke access if I connected Cursor, n8n, or Python to the OpenAI Gateway?",
            "a": "Open MCP & APIs, revoke the corresponding API Key, and every external client attempting to use it immediately receives HTTP 401.",
        },
        {
            "q": "10. Where can I find legal policies, changelog, support, and contact info?",
            "a": "Everything is published at https://andromeda-os.com: /changelog, /contact, /security, /privacy, /terms, /refunds, /acceptable-use, /about, and /careers.",
        },
    ],
    "pt": [
        {
            "q": '1. O Windows SmartScreen mostra "O Windows protegeu o computador" ao abrir o .exe. É seguro?',
            "a": "Sim. É um aviso padrão do Windows para instaladores recentes baixados diretamente. Baixe apenas de https://andromeda-os.com/download, clique em Mais informações e depois em Executar assim mesmo.",
        },
        {
            "q": "2. No macOS aparece que não é possível verificar o desenvolvedor.",
            "a": "Clique com o botão direito em ANDROMEDA OS em Aplicativos → Abrir → Abrir. Se persistir, acesse Ajustes do Sistema → Privacidade e Segurança → Abrir Mesmo Assim.",
        },
        {
            "q": "3. No Linux o .AppImage não abre com clique duplo.",
            "a": "Execute chmod +x ANDROMEDA-OS-2.1.8.AppImage && ./ANDROMEDA-OS-2.1.8.AppImage. Se faltar FUSE, instale libfuse2t64 (Ubuntu 24.04) ou use --appimage-extract-and-run.",
        },
        {
            "q": "4. Não recebi o e-mail com minha licença ANDR-... ou o Magic Link.",
            "a": "Verifique Spam, Promoções ou Lixo Eletrônico. Você também pode acessar https://andromeda-os.com/portal, informar seu e-mail de compra e gerar um novo link mágico na hora.",
        },
        {
            "q": '5. Aparece "Device seat limit reached" ao ativar minha licença.',
            "a": "Cada plano possui limite de dispositivos simultâneos (Community: 1, Pro: 2, Cloud: 3, Agency: 5, sub-licença CLIENT: 2). Acesse https://andromeda-os.com/portal, revogue um dispositivo antigo e ative novamente.",
        },
        {
            "q": "6. O que acontece se minha instância Cloud 24/7 aparecer como sleeping?",
            "a": "É o modo normal Sandstorm Auto-Sleep após 30 minutos sem tráfego. Nenhum dado é perdido: ao abrir o app, a PWA móvel ou enviar uma mensagem ao bot, o Auto-Wake desperta a instância automaticamente.",
        },
        {
            "q": "7. Não tenho GPU dedicada nem muita RAM. Posso usar o ANDROMEDA OS?",
            "a": "Sim! Selecione freellmapi/auto-free (0 MB, $0) em OpenModel & Ollama, ou use huihui_ai/qwen2.5-abliterate:3b (2.0 GB, mínimo 4 GB RAM). O Blood Browser consome apenas ~29 MB de RAM.",
        },
        {
            "q": "8. O Cyber Lab recusou uma solicitação com erro HTTP 400.",
            "a": "A trava ética bloqueia solicitações ofensivas sem autorização explícita. Reformule em escopo defensivo / AppSec / auditoria autorizada e marque a confirmação de escopo autorizado.",
        },
        {
            "q": "9. Como revogar acesso se conectei Cursor, n8n ou Python ao OpenAI Gateway?",
            "a": "Vá em MCP & APIs, revogue a API Key correspondente e qualquer cliente externo receberá HTTP 401 imediatamente.",
        },
        {
            "q": "10. Onde encontro políticas legais, changelog, suporte e contato?",
            "a": "Tudo está em https://andromeda-os.com: /changelog, /contact, /security, /privacy, /terms, /refunds, /acceptable-use, /about e /careers.",
        },
    ],
    "fr": [
        {
            "q": '1. Windows SmartScreen affiche "Windows a protégé votre ordinateur" sur le .exe. Est-ce sûr ?',
            "a": "Oui. C'est un avertissement habituel pour les installateurs récents. Téléchargez uniquement depuis https://andromeda-os.com/download, cliquez sur Informations complémentaires puis Exécuter quand même.",
        },
        {
            "q": "2. Sur macOS, le développeur ne peut pas être vérifié.",
            "a": "Faites clic droit sur ANDROMEDA OS dans Applications → Ouvrir → Ouvrir, ou passez par Réglages Système → Confidentialité et sécurité → Ouvrir quand même.",
        },
        {
            "q": "3. Sous Linux, le .AppImage ne s'ouvre pas au double-clic.",
            "a": "Exécutez chmod +x ANDROMEDA-OS-2.1.8.AppImage && ./ANDROMEDA-OS-2.1.8.AppImage. Si FUSE manque, installez libfuse2t64 ou ajoutez --appimage-extract-and-run.",
        },
        {
            "q": "4. Je n'ai pas reçu l'e-mail avec ma licence ANDR-... ou le Magic Link.",
            "a": "Vérifiez Spams et Promotions. Vous pouvez aussi aller sur https://andromeda-os.com/portal, saisir votre e-mail d'achat et demander un nouveau lien magique instantanément.",
        },
        {
            "q": '5. Erreur "Device seat limit reached" lors de l\'activation.',
            "a": "Chaque offre limite les postes simultanés (Community : 1, Pro : 2, Cloud : 3, Agency : 5, sous-licence CLIENT : 2). Révoquez un appareil inutilisé sur https://andromeda-os.com/portal puis réactivez.",
        },
        {
            "q": "6. Mon instance Cloud 24/7 apparaît en état sleeping.",
            "a": "C'est le mode Sandstorm Auto-Sleep après 30 minutes d'inactivité. Aucune donnée n'est perdue : dès que vous ouvrez l'app, la PWA mobile ou envoyez un message, Auto-Wake la réveille instantanément.",
        },
        {
            "q": "7. Je n'ai pas de GPU dédié ni beaucoup de RAM. Puis-je utiliser ANDROMEDA OS ?",
            "a": "Oui ! Choisissez freellmapi/auto-free (0 Mo, $0) dans OpenModel & Ollama, ou un modèle local léger comme huihui_ai/qwen2.5-abliterate:3b (2,0 Go, 4 Go RAM min). Blood Browser n'utilise que ~29 Mo de RAM.",
        },
        {
            "q": "8. Cyber Lab a refusé une requête avec HTTP 400.",
            "a": "La barrière éthique bloque les demandes offensives non autorisées. Reformulez dans un cadre défensif / AppSec / audit autorisé et cochez la confirmation de périmètre autorisé.",
        },
        {
            "q": "9. Comment révoquer l'accès de Cursor, n8n ou Python à l'OpenAI Gateway ?",
            "a": "Ouvrez MCP & APIs, révoquez la clé API concernée : tout client externe recevra immédiatement HTTP 401.",
        },
        {
            "q": "10. Où trouver les mentions légales, le changelog et le support ?",
            "a": "Tout est publié sur https://andromeda-os.com : /changelog, /contact, /security, /privacy, /terms, /refunds, /acceptable-use, /about et /careers.",
        },
    ],
    "de": [
        {
            "q": '1. Windows SmartScreen zeigt "Der Computer wurde durch Windows geschützt" bei der .exe. Ist sie sicher?',
            "a": "Ja. Das ist normal bei neuen Direkt-Download-Installern. Laden Sie nur von https://andromeda-os.com/download, klicken Sie auf Weitere Informationen und dann auf Trotzdem ausführen.",
        },
        {
            "q": "2. macOS meldet, dass der Entwickler nicht verifiziert werden kann.",
            "a": "Rechtsklick auf ANDROMEDA OS in Programme → Öffnen → Öffnen, oder Systemeinstellungen → Datenschutz & Sicherheit → Dennoch öffnen.",
        },
        {
            "q": "3. Unter Linux startet das .AppImage nicht per Doppelklick.",
            "a": "Führen Sie chmod +x ANDROMEDA-OS-2.1.8.AppImage && ./ANDROMEDA-OS-2.1.8.AppImage aus. Falls FUSE fehlt, installieren Sie libfuse2t64 oder nutzen Sie --appimage-extract-and-run.",
        },
        {
            "q": "4. Ich habe keine E-Mail mit meiner ANDR-...-Lizenz oder dem Magic Link erhalten.",
            "a": "Prüfen Sie Spam und Werbung. Auf https://andromeda-os.com/portal können Sie mit Ihrer Kauf-E-Mail sofort einen neuen Magic Link anfordern.",
        },
        {
            "q": '5. Meldung "Device seat limit reached" bei der Lizenzaktivierung.',
            "a": "Jeder Tarif hat ein Gerätelimit (Community: 1, Pro: 2, Cloud: 3, Agency: 5, CLIENT-Unterlizenz: 2). Widerrufen Sie ein ungenutztes Gerät unter https://andromeda-os.com/portal und aktivieren Sie erneut.",
        },
        {
            "q": "6. Meine 24/7-Cloud-Instanz zeigt den Status sleeping.",
            "a": "Das ist der normale Sandstorm-Auto-Sleep nach 30 Minuten ohne Traffic. Nichts geht verloren: Beim Öffnen der App, der mobilen PWA oder bei einer Bot-Nachricht weckt Auto-Wake sie automatisch auf.",
        },
        {
            "q": "7. Ich habe keine dedizierte GPU und wenig RAM. Funktioniert ANDROMEDA OS trotzdem?",
            "a": "Ja! Nutzen Sie freellmapi/auto-free (0 MB, $0) in OpenModel & Ollama oder huihui_ai/qwen2.5-abliterate:3b (2,0 GB, ab 4 GB RAM). Blood Browser verbraucht nur ~29 MB RAM.",
        },
        {
            "q": "8. Cyber Lab hat eine Anfrage mit HTTP 400 abgelehnt.",
            "a": "Das ethische Sicherheits-Gate blockiert nicht autorisierte offensive Anfragen. Formulieren Sie defensiv / AppSec / autorisiertes Audit und bestätigen Sie den autorisierten Geltungsbereich.",
        },
        {
            "q": "9. Wie widerrufe ich den Zugriff von Cursor, n8n oder Python auf das OpenAI Gateway?",
            "a": "Öffnen Sie MCP & APIs und widerrufen Sie den API-Key. Externe Clients erhalten sofort HTTP 401.",
        },
        {
            "q": "10. Wo finde ich Rechtliches, Changelog, Support und Kontakt?",
            "a": "Alles steht auf https://andromeda-os.com: /changelog, /contact, /security, /privacy, /terms, /refunds, /acceptable-use, /about und /careers.",
        },
    ],
    "zh": [
        {
            "q": '1. 打开 .exe 时 Windows SmartScreen 提示"Windows 已保护你的电脑"，安全吗？',
            "a": "安全。这是 Windows 对新发布直链安装包的常规提示。请确认仅从 https://andromeda-os.com/download 下载，点击「更多信息」→「仍要运行」。",
        },
        {
            "q": "2. macOS 提示无法验证开发者。",
            "a": "在「应用程序」中右键点击 ANDROMEDA OS → 打开 → 打开；如仍提示，前往系统设置 → 隐私与安全性 → 仍要打开。",
        },
        {
            "q": "3. Linux 上双击 .AppImage 无法启动。",
            "a": "运行 chmod +x ANDROMEDA-OS-2.1.8.AppImage && ./ANDROMEDA-OS-2.1.8.AppImage。若缺少 FUSE，请安装 libfuse2t64 或附加 --appimage-extract-and-run。",
        },
        {
            "q": "4. 没有收到包含 ANDR-... 许可证或 Magic Link 的邮件。",
            "a": "请检查垃圾邮件或推广文件夹；也可访问 https://andromeda-os.com/portal 输入购买邮箱即时重新发送魔法链接。",
        },
        {
            "q": '5. 激活许可证时提示 "Device seat limit reached"。',
            "a": "各套餐有同时设备上限（Community: 1, Pro: 2, Cloud: 3, Agency: 5, CLIENT 子许可: 2）。请在 https://andromeda-os.com/portal 吊销旧设备后再激活。",
        },
        {
            "q": "6. 我的 24/7 Cloud 实例显示 sleeping 怎么办？",
            "a": "这是 30 分钟无流量后的正常 Sandstorm Auto-Sleep 节能状态，不会丢失任何文件或记忆。打开应用、移动 PWA 或向机器人发消息即可自动唤醒，也可在 /portal 重启。",
        },
        {
            "q": "7. 没有独立显卡且内存较小，可以使用 ANDROMEDA OS 吗？",
            "a": "完全可以！在 OpenModel & Ollama 选择 freellmapi/auto-free（0 MB 下载，$0），或使用轻量本地模型 huihui_ai/qwen2.5-abliterate:3b（2.0 GB，最低 4 GB RAM）。Blood Browser 仅占约 29 MB 内存。",
        },
        {
            "q": "8. Cyber Lab 返回 HTTP 400 拒绝请求。",
            "a": "伦理安全门禁会拦截未经授权的攻击性请求。请改为防御性 / AppSec / 已授权审计范围，并在创建团队时勾选授权确认。",
        },
        {
            "q": "9. 如何撤销 Cursor、n8n 或 Python 对 OpenAI Gateway 的访问权限？",
            "a": "前往 MCP & APIs 撤销对应的 API Key，所有外部客户端将立即收到 HTTP 401。",
        },
        {
            "q": "10. 在哪里查看法律条款、更新日志、支持与联系方式？",
            "a": "全部公开在 https://andromeda-os.com：/changelog、/contact、/security、/privacy、/terms、/refunds、/acceptable-use、/about 和 /careers。",
        },
    ],
    "ja": [
        {
            "q": "1. .exe を開くと Windows SmartScreen に「Windows によって PC が保護されました」と表示されます。安全ですか？",
            "a": "はい、安全です。直接配布の新規インストーラーに対する標準的な警告です。必ず https://andromeda-os.com/download から入手し、「詳細情報」→「実行」を押してください。",
        },
        {
            "q": "2. macOS で開発元を検証できないと表示されます。",
            "a": "アプリケーション内の ANDROMEDA OS を右クリック → 開く → 開く を実行してください。表示が続く場合は システム設定 → プライバシーとセキュリティ → このまま開く を選択します。",
        },
        {
            "q": "3. Linux で .AppImage をダブルクリックしても起動しません。",
            "a": "chmod +x ANDROMEDA-OS-2.1.8.AppImage && ./ANDROMEDA-OS-2.1.8.AppImage を実行してください。FUSE がない場合は libfuse2t64 を導入するか --appimage-extract-and-run を付けて起動します。",
        },
        {
            "q": "4. ANDR-... ライセンスや Magic Link のメールが届きません。",
            "a": "迷惑メールやプロモーションフォルダを確認してください。https://andromeda-os.com/portal に購入メールアドレスを入力すれば即座に新しいマジックリンクを再送できます。",
        },
        {
            "q": "5. ライセンス認証時に「Device seat limit reached」と表示されます。",
            "a": "各プランに同時利用台数上限があります（Community: 1, Pro: 2, Cloud: 3, Agency: 5, CLIENT サブライセンス: 2）。https://andromeda-os.com/portal で不要な端末を解除して再認証してください。",
        },
        {
            "q": "6. 24/7 Cloud インスタンスが sleeping と表示されます。",
            "a": "30分無通信後の正常な Sandstorm Auto-Sleep です。ファイルや記憶は失われず、アプリやモバイル PWA を開くか Bot にメッセージを送ると Auto-Wake で自動起動します。/portal から再起動も可能です。",
        },
        {
            "q": "7. 専用 GPU や大容量 RAM がなくても ANDROMEDA OS は使えますか？",
            "a": "はい！OpenModel & Ollama で freellmapi/auto-free（0 MB、$0）を選ぶか、軽量ローカルモデルの huihui_ai/qwen2.5-abliterate:3b（2.0 GB、RAM 4 GB〜）を使えます。Blood Browser の消費メモリも約 29 MB です。",
        },
        {
            "q": "8. Cyber Lab で HTTP 400 エラーになりました。",
            "a": "倫理安全ゲートが未承認の攻撃的リクエストをブロックしています。防御・AppSec・承認済み監査の文脈で記述し、チーム作成時に承認範囲チェックを入れてください。",
        },
        {
            "q": "9. Cursor、n8n、Python に渡した OpenAI Gateway のアクセスを取り消すには？",
            "a": "MCP & APIs で該当 API Key を無効化すれば、外部クライアントは即座に HTTP 401 を受け取ります。",
        },
        {
            "q": "10. 法的ポリシー、変更履歴、サポート、お問い合わせはどこですか？",
            "a": "すべて https://andromeda-os.com に公開されています：/changelog、/contact、/security、/privacy、/terms、/refunds、/acceptable-use、/about、/careers。",
        },
    ],
}


def _build_sections_es() -> list[dict[str, Any]]:
    return [
        {
            "id": "onboarding",
            "badge": "01",
            "tabId": "enterprise",
            "title": "Inicio Rápido, Planes, Cloud 24/7 y App Móvil PWA",
            "summary": "Cómo activar tu licencia ANDR-..., instalar en Windows/macOS/Linux, lanzar tu instancia Cloud 24/7 en 1 clic y emparejar la App Móvil con voz.",
            "steps": [
                "Descarga el instalador nativo desde https://andromeda-os.com/download (Windows .exe, macOS .dmg o Linux .AppImage).",
                "Abre Enterprise & Plan → Mi Plan / Licencia, pega tu clave ANDR-... recibida por correo y pulsa Activar Licencia.",
                "Si tienes plan Cloud Hosted 24/7 ($79/mes), abre https://andromeda-os.com/portal y pulsa Lanzar Cloud 24/7 (aislamiento cgroups + Sandstorm Auto-Sleep/Auto-Wake).",
                "Para el celular, abre https://app.andromeda-os.com/mobile o escanea el QR en Migrar / Cron / Remoto y añádelo a pantalla de inicio.",
            ],
            "examples": [
                {
                    "title": "Activar licencia Pro y verificar asientos",
                    "command": "Enterprise & Plan → Mi Plan / Licencia → Pegar ANDR-PRO-... → Activar Licencia",
                    "expected": "Plan activo PRO con verificación anti-piratería ligada al hardware (2 asientos) y acceso a todos los módulos.",
                },
                {
                    "title": "Control por voz desde la App Móvil PWA",
                    "command": "Abrir https://app.andromeda-os.com/mobile → Pulsar micrófono → 'Crea un cron cada 2 horas para auditar métricas'",
                    "expected": "Transcripción Whisper + ejecución directa en tu harness y respuesta hablada con TTS neural.",
                },
            ],
            "proTip": "En Cloud 24/7 cada cliente corre en su propio proceso y carpeta aislada (/var/lib/andromeda-tenants/<slug>) con token único; tus bots nunca se mezclan con los de nadie.",
        },
        {
            "id": "master-guide",
            "badge": "02",
            "tabId": "guide",
            "title": "Guía Maestro Omni (55 Herramientas), Mascota Flotante e Idiomas",
            "summary": "Un solo chat (y la mascota flotante en la esquina inferior) conectado a las 55 herramientas del harness con streaming SSE y cambio de idioma en 1 clic.",
            "steps": [
                "Haz clic en Guía Maestro en la barra superior o abre la mascota flotante Andromeda.",
                "Cambia el idioma en la esquina superior derecha (ES / EN / PT / FR / DE / ZH / JA): toda la interfaz, el Guía Maestro y esta Guía Práctica cambian automáticamente.",
                "Escribe tu objetivo en lenguaje natural o usa comandos /slash; aprueba y ejecuta el plan en 1 clic.",
            ],
            "examples": [
                {
                    "title": "Encadenar investigación + Consejo + Slides",
                    "command": "Investiga el mercado de pagos B2B en México, debate 3 modelos de precios en el Consejo y genera una presentación ejecutiva en Andromeda Slides.",
                    "expected": "Plan multi-paso que ejecuta web_research → council_debate → generate_slides automáticamente.",
                },
                {
                    "title": "Diagnóstico completo del sistema en 1 frase",
                    "command": "Muéstrame el estado de modelos Ollama, ahorro de lean-ctx y mis tareas Cron activas.",
                    "expected": "Invoca openmodel_manage + token_saver_status + cron_schedule y devuelve reporte consolidado.",
                },
            ],
            "proTip": "Puedes usar la mascota flotante desde cualquier pestaña para lanzar acciones en segundo plano sin perder lo que estabas viendo.",
        },
        {
            "id": "slash-commands",
            "badge": "03",
            "tabId": "guide",
            "title": "Los 9 Comandos Power Slash (/grill-me … /swarm-scale)",
            "summary": "Atajos de alto impacto inspirados en ingeniería de élite disponibles en el Guía Maestro y en la barra móvil PWA.",
            "steps": [
                "En Guía Maestro (o Móvil PWA), haz clic en cualquiera de los 9 chips o escribe el comando manualmente.",
                "Empieza proyectos grandes con /grill-me → /plan → /boost o /swarm-scale.",
                "Guarda aprendizajes permanentes con /learn y automatiza tareas repetitivas con /schedule.",
            ],
            "examples": [
                {
                    "title": "/grill-me + /plan (evitar adivinar antes de construir)",
                    "command": "/grill-me crear SaaS B2B de logística en LATAM",
                    "expected": "Hace 4 preguntas clave de negocio/arquitectura y luego sintetiza un brief profesional listo para /plan.",
                },
                {
                    "title": "/boost (Solve → Verify → Fix hasta 0 errores)",
                    "command": "/boost diseñar arquitectura zero-trust multi-tenant con SQLite WAL y pruebas",
                    "expected": "Genera solución, ejecuta verificación adversarial con score /100 y corrige iterativamente.",
                },
                {
                    "title": "/swarm-scale (Enjambre masivo de 6 etapas)",
                    "command": "/swarm-scale crews=2 helpers=2 diseñar arquitectura y tests de billing SaaS",
                    "expected": "Crea 5 tablas SQLite WAL, cola atómica sin duplicados, Git Worktrees, tests locales y Grader.",
                },
            ],
            "proTip": "Los 9 comandos completos son: /grill-me, /plan, /boost, /goal, /teamwork, /schedule, /learn, /compact y /swarm-scale.",
        },
        {
            "id": "multi-agent",
            "badge": "04",
            "tabId": "org",
            "title": "Enjambre 6 Etapas, Org & Swarm, Git Worktrees y Karpathy Loop",
            "summary": "Coordina equipos paralelos sin trabajo duplicado, aísla cada agente en su propia rama Git y optimiza resultados con bucle Keep/Rollback.",
            "steps": [
                "Abre Org & Swarm para crear grupos de especialistas y lanzar proyectos con useWorktrees activado.",
                "Usa la tarjeta Massive Swarm 6-Stage para tareas grandes con cola atómica, lease renewal, work stealing y Grader automático.",
                "En Karpathy Loop, define una métrica verificable: cada iteración que mejora hace KEEP; si empeora hace ROLLBACK exacto.",
            ],
            "examples": [
                {
                    "title": "Proyecto paralelo aislado con Git Worktrees",
                    "command": "/teamwork diseñar API de facturación, panel admin y suite de tests en ramas paralelas",
                    "expected": "Cada rol trabaja en su propio Git worktree aislado, muestra diff y hace merge limpio sin pisarse.",
                },
                {
                    "title": "Optimización automática con Karpathy Ratchet Loop",
                    "command": "Karpathy Loop → Objetivo: reducir latencia del endpoint /search manteniendo 100% tests en verde",
                    "expected": "Historial de iteraciones con puntuación, commits KEEP aceptados y ROLLBACK seguro en regresiones.",
                },
            ],
            "proTip": "Combina Git Worktrees + Massive Swarm cuando varios agentes editan el mismo repositorio simultáneamente.",
        },
        {
            "id": "companies-hub",
            "badge": "05",
            "tabId": "super-company",
            "title": "Super Empresas, Bots, Investigación Web Multilingüe y Skills Hub",
            "summary": "Construye empresas autónomas completas investigando en 7 idiomas (ES/EN/ZH-Baidu/FR/DE/JA/PT) y reutiliza skills con / y @.",
            "steps": [
                "Abre Creador Super Empresa, escribe tu nicho y activa Investigación Multilingüe + Auto-Refresco periódico.",
                "Revisa las SKILL.md creadas automáticamente (los archivos temporales descargados se eliminan solos para no llenar tu disco).",
                "En Gateway & Hub / Plugins & Skills, instala o publica skills y llámalas en cualquier chat con /comando o @skill.",
            ],
            "examples": [
                {
                    "title": "Lanzar Super Empresa con aprendizaje multilingüe",
                    "command": "Creador Super Empresa → 'Agencia B2B de automatización WhatsApp para clínicas dentales' → Idiomas: ES, EN, ZH, FR",
                    "expected": "Organigrama completo de bots (Ventas, Marketing, Soporte, Finanzas) + SKILL.md traducidas a tu idioma.",
                },
                {
                    "title": "Convertir una lección en Skill permanente",
                    "command": "/learn siempre validar firmas HMAC con tolerancia de 300 segundos antes de procesar webhooks de pago",
                    "expected": "Genera una SKILL.md indexada e invocable desde todos tus bots.",
                },
            ],
            "proTip": "Activa Auto-Refresh semanal en tu Super Empresa para que tus bots sigan aprendiendo nuevas técnicas del mercado automáticamente.",
        },
        {
            "id": "research-lab",
            "badge": "06",
            "tabId": "research-lab",
            "title": "Research & Investigation Lab (Ciencia e I+D Global)",
            "summary": "Investiga cualquier disciplina científica o técnica consultando bases reales (PubMed, arXiv, OpenAlex, Europe PMC, ClinicalTrials) en varios idiomas.",
            "steps": [
                "Abre Research & Investigation y elige un preset o escribe CUALQUIER tema (energía, biomedicina, materiales, astronomía, IA, economía).",
                "Pulsa Iniciar Laboratorio: consulta papers reales con PMID/DOI/arXiv, construye un equipo científico y genera un Dossier + SKILL.md.",
                "Usa Evolucionar (v2, v3...) y Auto-Refresco para avanzar la investigación de forma continua.",
            ],
            "examples": [
                {
                    "title": "Baterías de estado sólido de sodio-ion (Energía)",
                    "command": "Tema: 'Electrolitos sólidos cerámicos para baterías de sodio-ion de alta densidad energética' → Idiomas: EN, ZH, DE, JA",
                    "expected": "Dossier científico con citas reales de arXiv/OpenAlex/PubMed, equipo de especialistas y skills traducidas.",
                },
                {
                    "title": "Biofirmas atmosféricas en exoplanetas (Astronomía)",
                    "command": "Tema: 'Detección espectroscópica JWST de biofirmas en exoplanetas sub-Neptuno'",
                    "expected": "Revisión multi-fuente con DOIs reales, hipótesis ordenadas y despliegue de 4 bots científicos en 1 clic.",
                },
            ],
            "proTip": "Todos los PDFs y descargas temporales del laboratorio se eliminan automáticamente al terminar cada síntesis.",
        },
        {
            "id": "cyber-lab",
            "badge": "07",
            "tabId": "cybersecurity-lab",
            "title": "Cybersecurity Lab, Heretic Abliteration y AppSec SAST",
            "summary": "Auditoría defensiva OWASP Top 10, ingesta segura de repos públicos de ciberseguridad con Ollama local y planes Heretic según tu hardware.",
            "steps": [
                "Abre Cybersecurity & Hacking para buscar repos públicos en GitHub (ej. OWASP/CheatSheetSeries) e ingerirlos como SKILL.md (el clon temporal se borra al finalizar).",
                "Consulta el panel Heretic para ver tu RAM/GPU real y qué modelos abliterated (3B–32B) corren fluidos en tu equipo.",
                "En Seguridad AppSec, pega código o señala un directorio para detectar SQLi, XSS, IDOR y secretos hardcodeados.",
            ],
            "examples": [
                {
                    "title": "Ingesta defensiva de OWASP CheatSheetSeries",
                    "command": "Cyber Lab → Buscar 'OWASP/CheatSheetSeries' → Ingerir Repo con Ollama local",
                    "expected": "Sintetiza SKILL.md defensivas listas para tus bots AppSec y borra el repositorio clonado.",
                },
                {
                    "title": "Crear equipo Red/Blue autorizado",
                    "command": "Misión: 'Auditoría defensiva AppSec de API REST multi-tenant' → Marcar 'Confirmo alcance autorizado' → Desplegar",
                    "expected": "Despliega especialistas defensivos y checklist OWASP; las peticiones ofensivas no autorizadas se bloquean (HTTP 400).",
                },
            ],
            "proTip": "Si no tienes GPU dedicada, el panel Heretic recomienda automáticamente modelos cuantizados 3B/7B compatibles con CPU + RAM.",
        },
        {
            "id": "models-browser-mcp",
            "badge": "08",
            "tabId": "openmodel-ollama",
            "title": "OpenModel/Ollama, Ling-3.3-flash, vLLM, Blood Browser y MCP/APIs",
            "summary": "Modelos locales $0 o gratuitos en la nube, ahorro 60–95% de tokens con lean-ctx (Rust), navegador headless de ~29 MB RAM con proxy BYO y OpenAI Gateway.",
            "steps": [
                "En OpenModel & Ollama selecciona freellmapi/auto-free (0 MB), openrouter/inclusionai/ling-3.3-flash (560B MoE · 1M ctx), descarga modelos Ollama locales o conecta tu servidor vLLM 0.36.0.",
                "En Blood Browser extrae Markdown limpio, tablas, enlaces, capturas o PDFs (~29 MB RAM) y configura un proxy BYO HTTP/SOCKS5 si lo necesitas.",
                "En MCP & APIs crea una API Key (ANDR-API-...) para conectar Claude Desktop, Cursor, n8n o Python a /mcp y /v1/chat/completions.",
            ],
            "examples": [
                {
                    "title": "Extraer datos estructurados con Blood Browser",
                    "command": "Blood Browser → Acción: extract → URL: https://ejemplo.com → Spec: {\"titulo\":\"h1\",\"precio\":\".price\"}",
                    "expected": "JSON limpio en milisegundos usando ~29 MB RAM y limpieza automática de temporales.",
                },
                {
                    "title": "Conectar Cursor o Python al OpenAI Gateway",
                    "command": "MCP & APIs → Crear API Key → Base URL: https://app.andromeda-os.com/v1 · Model: andromeda-auto",
                    "expected": "Respuestas streaming SSE compatibles con el SDK oficial de OpenAI y revocación inmediata en 1 clic.",
                },
            ],
            "proTip": "Usa el botón Prewarm en OpenModel para mantener tu modelo Ollama caliente en memoria y reducir la latencia de ~5.8s a ~180ms.",
        },
        {
            "id": "automations",
            "badge": "09",
            "tabId": "setup-auto",
            "title": "Automatizaciones 24/7: Cron, Setup Auto HITL, Macros y Sandbox",
            "summary": "Programa tareas recurrentes 24/7, configura cuentas con aprobación humana (HITL), graba macros reutilizables y lanza sandboxes locales.",
            "steps": [
                "En Migrar / Cron / Remoto (o con /schedule) programa tareas por intervalo o diarias y pruébalas con Ejecutar ahora.",
                "En Automatización Setup genera el checklist de cuentas/APIs y usa Setup Auto HITL para que el navegador pause cuando necesite tu confirmación o 2FA.",
                "En Macros & Skills graba secuencias repetitivas y conviértelas en skills; en Playbooks & Sandbox prueba prototipos aislados.",
            ],
            "examples": [
                {
                    "title": "Reporte diario automático por Cron 24/7",
                    "command": "/schedule cada 60 min revisar salud del bridge, ahorro lean-ctx y resumen ROI",
                    "expected": "Tarea persistente ejecutándose 24/7 en el scheduler con historial y botón Run Now.",
                },
                {
                    "title": "Checklist + sesión guiada Setup Auto HITL",
                    "command": "Automatización Setup → Objetivo: 'Conectar Stripe, Resend y Telegram para SaaS' → Generar Plan → Iniciar HITL",
                    "expected": "Checklist paso a paso y flujo interactivo con pausa humana en credenciales/pagos.",
                },
            ],
            "proTip": "En Cloud 24/7 tus tareas Cron siguen corriendo incluso con tu computadora apagada.",
        },
        {
            "id": "strategy-media",
            "badge": "10",
            "tabId": "council",
            "title": "Consejo Multi-LLM, Canvas Plugins, Slides, Video MP4 y Gateway",
            "summary": "Debate decisiones clave con 3 expertos IA, crea widgets interactivos, presentaciones ejecutivas, videos MP4 con voz neural gratuita y mensajería omnicanal.",
            "steps": [
                "En Consejo Multi-LLM elige uno de los 6 presets (Monetización, Programación, Investigación, Growth, Automatización, Red Team) y lanza el debate.",
                "En Canvas & Plugins construye micro-widgets HTML/CSS/JS; en Video & YouTube genera guion viral + voz neural + render MP4 con FFmpeg.",
                "En Gateway & Hub conecta canales WhatsApp, Telegram, Discord y Slack hacia tus agentes.",
            ],
            "examples": [
                {
                    "title": "Debate de precios en Consejo Multi-LLM",
                    "command": "Consejo Multi-LLM → Preset: Monetización → 'Cómo estructurar planes Pro, Cloud y Agency para maximizar LTV'",
                    "expected": "Análisis desde 3 perspectivas distintas + veredicto accionable consolidado.",
                },
                {
                    "title": "Crear video corto MP4 listo para publicar",
                    "command": "Video & YouTube → Tema: '5 formas de ahorrar 80% de tokens con IA local' → Generar Guion → Renderizar MP4",
                    "expected": "Archivo MP4 real con locución neural gratuita listo para descargar.",
                },
            ],
            "proTip": "Combina Consejo Multi-LLM + Andromeda Slides para preparar propuestas comerciales ejecutivas en minutos.",
        },
        {
            "id": "enterprise-memory",
            "badge": "11",
            "tabId": "enterprise",
            "title": "Suite Enterprise: Vault AES-256, ROI, KG, Audit, Memoria RL y Settings",
            "summary": "Seguridad empresarial, control financiero P&L, grafo de conocimiento compartido, memoria episódica FTS5 exportable a RL y multi-tenant Agency.",
            "steps": [
                "Guarda API keys y secretos cifrados en Enterprise & Plan → Vault AES-256.",
                "Registra ingresos/costos en Finanzas ROI & P&L, documenta decisiones en Knowledge Graph y audita cada acción en Audit Trail.",
                "Usa Memoria Episódica FTS5 (en RAG & Router) para recordar lecciones pasadas y exportar datasets JSONL en formatos atropos, sharegpt u openai.",
            ],
            "examples": [
                {
                    "title": "Exportar trayectorias para fine-tuning RL",
                    "command": "RAG & Router → Memoria Episódica → Filtrar minReward >= 0.8 → Exportar JSONL (atropos / sharegpt / openai)",
                    "expected": "Dataset .jsonl válido y limpio listo para entrenar o evaluar modelos propios.",
                },
                {
                    "title": "Emitir sub-licencias de marca blanca (Plan Agency)",
                    "command": "https://andromeda-os.com/portal → Panel Agency → Crear sub-licencia para cliente (hasta 25 clientes aislados)",
                    "expected": "Clave ANDR-CLIENT-... independiente con 2 asientos y revocación en 1 clic.",
                },
            ],
            "proTip": "RAG RBAC separa automáticamente documentos por departamento (dev, marketing, general, monetización) evitando fugas de contexto.",
        },
        {
            "id": "playbooks-e2e",
            "badge": "12",
            "tabId": "playbooks",
            "title": "5 Flujos Maestros End-to-End (Recetas de Principio a Fin)",
            "summary": "Combina múltiples módulos de ANDROMEDA OS para obtener resultados completos de negocio, ingeniería, ciencia y contenido en minutos.",
            "steps": [
                "Receta 1 (Agencia SaaS en 15 min): /grill-me → Super Empresa → Consejo Monetización → Andromeda Slides → Cron 24/7.",
                "Receta 2 (Laboratorio Científico 24/7): Research Lab (EN/ZH/DE) → Evolucionar v2 → Desplegar bots → Auto-Refresh semanal.",
                "Receta 3 (Auditoría de Seguridad Completa): Cyber Lab ingest-repo OWASP → Seguridad AppSec SAST → /boost corrección en Git Worktree.",
                "Receta 4 (Fábrica de Contenido): Investigar Web Multilingüe → Video & YouTube Script → Render MP4 → Andromeda Slides.",
                "Receta 5 (Control Total Móvil): Instalar PWA https://app.andromeda-os.com/mobile → Dictar por voz → Aprobar HITL desde el celular.",
            ],
            "examples": [
                {
                    "title": "Disparar un flujo maestro desde el Guía Maestro",
                    "command": "/plan lanzar auditoría AppSec de mi API, crear equipo defensivo, guardar hallazgos en Knowledge Graph y generar presentación ejecutiva",
                    "expected": "Plan editable paso a paso con herramientas reales listas para aprobar y ejecutar de principio a fin.",
                },
            ],
            "proTip": "Consulta la pestaña FAQ (10) de esta misma guía ante cualquier duda sobre SmartScreen, macOS, Linux, licencias o Cloud Auto-Sleep.",
        },
        {
            "id": "marketplace-certified",
            "badge": "13",
            "tabId": "marketplace",
            "title": "Marketplace Certificado (Humanos + Agent-to-Agent · 70/30)",
            "summary": "Adquiere, instala en 1 clic e invoca con / y @ los 14 activos oficiales (6 gratis, 8 de pago único), o publica tus propios desarrollos y cobra el 70% en tu Wallet.",
            "steps": [
                "Abre la pestaña Marketplace en la barra superior o visita https://andromeda-os.com/marketplace.",
                "Filtra por tipo (Skills, Plugins, Super Empresas, Bots, Ciberseguridad, Research Labs, Playbooks) y por Gratis o Pago Único.",
                "Pulsa Instalar en 1 clic en activos gratuitos o comprados: el harness verifica SHA-256 + firma digital HMAC-SHA256 antes de escribir archivos.",
                "Invoca cualquier activo instalado en Guía Maestro, Popup Flotante o Móvil PWA usando su /comando o @trigger.",
                "Si eres Developer: regístrate en https://andromeda-os.com/creator, supera la revisión manual y escáner SAST, y cobra el 70% (comisión Stripe incluida en el 70%) con retiros ≥ $50 por PayPal, Transferencia Bancaria, USDC o USDT.",
            ],
            "examples": [
                {
                    "title": "Instalar y usar un activo gratuito (Sales Closer Skill)",
                    "command": "Marketplace → b2b-sales-closer → Instalar en 1 clic → Guía Maestro: /b2b-closer redacta secuencia cold email B2B",
                    "expected": "Skill verificada e instalada en segundos; se resuelve automáticamente con /b2b-closer o @b2b-closer.",
                },
                {
                    "title": "Adquirir una Super Empresa completa (Pago Único)",
                    "command": "https://andromeda-os.com/marketplace/super-clinica-whatsapp → Comprar ($99 Pago Único) → Instalar en Harness",
                    "expected": "Entrega inmediata del token de descarga firmado; instala organigrama, bots y guías de uso en 1 clic.",
                },
                {
                    "title": "Descubrimiento Agent-to-Agent (A2A) y MCP",
                    "command": "GET https://andromeda-os.com/.well-known/andromeda-marketplace.json  ·  MCP: andromeda_marketplace_discover",
                    "expected": "Catálogo estructurado legible por agentes IA para descubrir e instalar herramientas certificadas sin evadir pagos.",
                },
            ],
            "proTip": "Todos los ingresos del Marketplace tienen hold anti-contracargo de 14 días (pending → available). El mínimo de retiro es $50 USD.",
        },
        {
            "id": "app-factory-suite",
            "badge": "14",
            "tabId": "app-factory",
            "title": "Creación de Apps (App Factory), Agentes Móviles, Motion Studio y Outcome Engine",
            "summary": "Detecta apps rentables en EE. UU./Europa/Asia/LATAM, mina dolores en foros, calcula Unit Economics por meta $/mes, genera apps reales, pruébalas en celular y escala con Super Empresas.",
            "steps": [
                "Abre Creación de Apps en la barra superior (o pide al Guía Maestro / Popup Flotante ejecutar app_factory).",
                "En Radar Global & Arbitraje, elige regiones (US, EU, ASIA, CN, JP, LATAM), activa Filter mega-publishers y pulsa Escanear Apps Ganadoras (o importa CSV/JSON de 22 fuentes).",
                "Usa Dolores en Foros (Hacker News, GitHub, Reddit) o Meta de Ganancias ($/mes y $/año) para validar la oportunidad antes de programar.",
                "En Fábrica & Apps Listas, elige stack (Expo React Native, Andromeda iOS Native Builder Swift/SwiftUI, Flutter o PWA), genera el proyecto real e inyecta APIs desde Andromeda Open APIs Directory.",
                "Genera el plan QA en Andromeda Mobile Agents, el anuncio vertical en Andromeda Motion Studio (MP4 real), y pulsa Lanzar Super Empresa + Outcome Engine para optimizar semana a semana.",
            ],
            "examples": [
                {
                    "title": "Arbitraje legal Asia/EE. UU. → LATAM",
                    "command": "Creación de Apps → Radar Global (CN, JP, US) → Escanear → Adapt → LATAM",
                    "expected": "Blueprint 100% original (nueva marca, 5 brechas 1★ a superar, monetización y localización) listo para pasar al builder.",
                },
                {
                    "title": "Calcular qué app crear para $5,000/mes",
                    "command": "Meta de Ganancias → Monthly goal: 5000 · Budget: 500 · Market: US & LATAM → Calcular Plan Financiero",
                    "expected": "Unit Economics exactos (173 usuarios a $29/mes, LTV $527.27, CAC máx $175.76) + 3 apps recomendadas + roadmap 90 días.",
                },
                {
                    "title": "Explorar los 3 ejemplos ya construidos y Outcome Engine",
                    "command": "Fábrica & Apps Listas → finflow-latam (Swift/iOS + MP4 real) · dentalsync-pocket (Expo) · pulsehabits-web (PWA)",
                    "expected": "Archivos reales en disco, planes QA 6/6, metas MRR activas y botón Plan Next Sprint usando Memoria Episódica.",
                },
            ],
            "proTip": "Andromeda API Synthesizer oculta automáticamente cookies, tokens, Authorization y contraseñas ([REDACTED_BY_ANDROMEDA]) al convertir sitios en clientes TS/Python o tools MCP.",
        },
        {
            "id": "teach-task-benchmark",
            "badge": "15",
            "tabId": "setup-auto",
            "title": "Grabar y Enseñar Tarea (1 Clic) & Comparativa Benchmark (6 Plataformas)",
            "summary": "Enseña cualquier flujo visual una sola vez desde el Popup Flotante o el Móvil PWA: ANDROMEDA OS lo compila en workflow.json + SKILL.md permanente, oculta secretos ([REDACTED_BY_ANDROMEDA]), pausa en HITL 2FA y lo ejecuta 24/7 gratis en local o Cloud. Incluye matriz comparativa frente a Grok Bot, Meta Muse, OpenClaw, Orca y Hermes.",
            "steps": [
                "Abre el Popup Flotante de Andromeda (esquina inferior) o el Móvil PWA en /mobile y pulsa 'Grabar y Enseñar Tarea (1 clic)'.",
                "Escribe nombre y URL opcional (validación anti-SSRF activa). Añade pasos: URL/API, Click, Escribir (auto-redacción de contraseñas/tokens), Extraer (json:ruta / regex), Verificar (assert real) o Pausa HITL 2FA.",
                "Elige frecuencia 24/7 (Cada 1h / 6h / 24h / 7 días o manual) y pulsa 'Guardar 24/7 + SKILL.md'.",
                "Pulsa 'Ejecutar' para probar al instante; si hay pausa HITL, aprueba con 1 clic para reanudar desde el paso siguiente.",
                "Revisa la pestaña 'Benchmark (6)' arriba para ver la comparativa completa frente a Grok Bot, Meta Muse, OpenClaw, Orca y Hermes.",
            ],
            "examples": [
                {
                    "title": "Monitor 24/7 de Apps + Foros (sin pagar tokens en nube)",
                    "command": "Popup Flotante → Grabar Tarea → URL: https://itunes.apple.com/us/rss/topfreeapplications/limit=5/json → Extraer json:feed.entry → Assert min_length 1 → Guardar cada 6h",
                    "expected": "Compila workflow.json + SKILL.md, ejecuta 6/6 PASS con datos reales y se auto-ejecuta cada 6h.",
                },
                {
                    "title": "Flujo CRM B2B con Secretos Ocultos y Checkpoint HITL 2FA",
                    "command": "Grabar → type password='...' (auto-redactado) → hitl_pause 'Aprobar 2FA CRM' → navigate/extract → Ejecutar → Aprobar HITL",
                    "expected": "Guarda [REDACTED_BY_ANDROMEDA], se detiene exactamente en paused_hitl y completa al aprobar.",
                },
            ],
            "proTip": "A diferencia de las soluciones que cobran $30–$200/mes por pool de tokens en la nube, Teach-a-Task en ANDROMEDA OS corre por $0 en local/Ollama o con tus propias llaves BYOK.",
        },
    ]


def _build_sections_en() -> list[dict[str, Any]]:
    return [
        {
            "id": "onboarding",
            "badge": "01",
            "tabId": "enterprise",
            "title": "Quick Start, Plans, 24/7 Cloud & Mobile Voice PWA",
            "summary": "Activate your ANDR-... license, install on Windows/macOS/Linux, launch an isolated 24/7 Cloud node in 1 click, and pair the Mobile Voice PWA.",
            "steps": [
                "Download the native installer at https://andromeda-os.com/download (Windows .exe, macOS .dmg, or Linux .AppImage).",
                "Open Enterprise & Plan → My Plan / License, paste your ANDR-... key from email, and click Activate License.",
                "On Cloud Hosted 24/7 ($79/mo), open https://andromeda-os.com/portal and click Launch Cloud 24/7 (cgroups isolation + Sandstorm Auto-Sleep/Auto-Wake).",
                "On your phone, open https://app.andromeda-os.com/mobile or scan the QR inside Migrate / Cron / Remote and tap Add to Home Screen.",
            ],
            "examples": [
                {
                    "title": "Activate Pro license & verify hardware seats",
                    "command": "Enterprise & Plan → My Plan / License → Paste ANDR-PRO-... → Activate License",
                    "expected": "Active PRO tier with hardware-bound anti-piracy seats (2 devices) and full module unlock.",
                },
                {
                    "title": "Voice command from Mobile PWA",
                    "command": "Open https://app.andromeda-os.com/mobile → Tap mic → 'Schedule a cron every 2 hours to audit system metrics'",
                    "expected": "Whisper transcription + live execution on your harness with neural TTS voice reply.",
                },
            ],
            "proTip": "Every 24/7 Cloud customer runs in a dedicated isolated directory and systemd service with a unique token — your bots and data are never shared.",
        },
        {
            "id": "master-guide",
            "badge": "02",
            "tabId": "guide",
            "title": "Master Guide Omni (55 Tools), Floating Mascot & Languages",
            "summary": "One natural-language chat (plus the floating Andromeda assistant) wired to all 55 tools with SSE streaming and 1-click language switching.",
            "steps": [
                "Click Master Guide in the top bar or open the floating Andromeda mascot in the bottom-right corner.",
                "Switch languages anytime in the top-right selector (ES / EN / PT / FR / DE / ZH / JA): UI, Master Guide, and this Practical Guide update immediately.",
                "Describe your goal or type a /slash command; review the generated plan and execute in 1 click.",
            ],
            "examples": [
                {
                    "title": "Chain web research + Council + Slides",
                    "command": "Research B2B payments in North America, debate 3 pricing models in the Council, and generate an executive Andromeda Slides deck.",
                    "expected": "Multi-step plan running web_research → council_debate → generate_slides automatically.",
                },
                {
                    "title": "Full system health check in one sentence",
                    "command": "Show Ollama model status, lean-ctx token savings, and active 24/7 Cron schedules.",
                    "expected": "Calls openmodel_manage + token_saver_status + cron_schedule and returns a unified report.",
                },
            ],
            "proTip": "Use the floating mascot from any tab to trigger background tasks without leaving your current workspace.",
        },
        {
            "id": "slash-commands",
            "badge": "03",
            "tabId": "guide",
            "title": "All 9 Power Slash Commands (/grill-me … /swarm-scale)",
            "summary": "High-leverage engineering & business workflows available in Master Guide and the Mobile PWA slash bar.",
            "steps": [
                "In Master Guide (or Mobile PWA), tap any of the 9 slash chips or type the command directly.",
                "Kick off complex projects with /grill-me → /plan → /boost or /swarm-scale.",
                "Capture permanent SOPs with /learn and automate recurring work with /schedule.",
            ],
            "examples": [
                {
                    "title": "/grill-me before building",
                    "command": "/grill-me build a B2B SaaS for logistics automation in the US",
                    "expected": "Asks 4 sharp clarifying questions and synthesizes a clear architectural brief.",
                },
                {
                    "title": "/boost (Solve → Verify → Fix)",
                    "command": "/boost design a multi-tenant zero-trust SQLite WAL architecture with automated tests",
                    "expected": "Solves, runs adversarial verification with /100 score, and iterates until passing.",
                },
                {
                    "title": "/swarm-scale (6-Stage Massive Swarm)",
                    "command": "/swarm-scale crews=2 helpers=2 design SaaS billing architecture and unit tests",
                    "expected": "Creates 5 SQLite WAL tables, atomic claim queue, Git Worktrees, local tests, and Grader.",
                },
            ],
            "proTip": "All 9 commands: /grill-me, /plan, /boost, /goal, /teamwork, /schedule, /learn, /compact, and /swarm-scale.",
        },
        {
            "id": "multi-agent",
            "badge": "04",
            "tabId": "org",
            "title": "6-Stage Swarm, Org & Swarm, Git Worktrees & Karpathy Loop",
            "summary": "Coordinate parallel specialist crews with zero duplicate work, isolated Git branches per agent, and Keep/Rollback ratchet optimization.",
            "steps": [
                "Open Org & Swarm to create specialist teams and run projects with useWorktrees enabled.",
                "Use Massive Swarm 6-Stage for large workloads with atomic task claiming, lease renewal, work stealing, and automated grading.",
                "Use Karpathy Loop with a verifiable metric: improvements KEEP; regressions ROLLBACK cleanly.",
            ],
            "examples": [
                {
                    "title": "Parallel isolated worktrees",
                    "command": "/teamwork build billing API, admin dashboard, and test suite in parallel Git worktrees",
                    "expected": "Each role edits an isolated branch, inspects diffs, and merges cleanly without conflicts.",
                },
                {
                    "title": "Karpathy Ratchet optimization",
                    "command": "Karpathy Loop → Goal: cut /search latency by 40% while keeping 100% unit tests passing",
                    "expected": "Logged iterations with score progression, KEEP commits, and safe ROLLBACK on failures.",
                },
            ],
            "proTip": "Always enable Git Worktrees when running multiple code-writing agents on the same repository.",
        },
        {
            "id": "companies-hub",
            "badge": "05",
            "tabId": "super-company",
            "title": "Super Companies, Bot Creator, Multilingual Research & Skills Hub",
            "summary": "Build autonomous companies by mining 7 languages (ES/EN/ZH-Baidu/FR/DE/JA/PT) and invoke reusable skills via / and @.",
            "steps": [
                "Open Super Company Builder, enter your niche, and enable Multilingual Research + periodic Auto-Refresh.",
                "Inspect generated SKILL.md files (downloaded temporary sources are auto-deleted to save disk space).",
                "In Gateway & Hub / Plugins & Skills, install or publish items and trigger them with /command or @skill.",
            ],
            "examples": [
                {
                    "title": "Launch an autonomous Super Company",
                    "command": "Super Company Builder → 'B2B WhatsApp automation agency for dental clinics' → Languages: EN, ES, ZH, FR",
                    "expected": "Full specialist bot org chart + translated SKILL.md files ready to deploy.",
                },
                {
                    "title": "Turn a rule into a permanent Skill",
                    "command": "/learn always verify Stripe HMAC signatures with a 300-second replay window before provisioning",
                    "expected": "Creates a reusable SKILL.md indexed across your bots.",
                },
            ],
            "proTip": "Enable weekly Auto-Refresh on your Super Company so your bots continuously absorb fresh market playbooks.",
        },
        {
            "id": "research-lab",
            "badge": "06",
            "tabId": "research-lab",
            "title": "Research & Investigation Lab (Global Science & R&D)",
            "summary": "Investigate any scientific or technical field across live databases (PubMed, arXiv, OpenAlex, Europe PMC, ClinicalTrials) in multiple languages.",
            "steps": [
                "Open Research & Investigation and pick a preset or enter ANY topic (energy, biomedicine, materials, astronomy, AI, economics).",
                "Click Start Lab to fetch real PMID/DOI/arXiv papers, assemble a specialist research team, and synthesize a Dossier + SKILL.md.",
                "Use Evolve (v2, v3...) and Auto-Refresh to advance discoveries continuously.",
            ],
            "examples": [
                {
                    "title": "Solid-state sodium-ion batteries (Energy)",
                    "command": "Topic: 'Ceramic solid electrolytes for high-energy-density sodium-ion batteries' → Languages: EN, ZH, DE, JA",
                    "expected": "Real citations from arXiv/OpenAlex/PubMed, specialist research crew, and translated skills.",
                },
                {
                    "title": "Exoplanet atmospheric biosignatures (Astronomy)",
                    "command": "Topic: 'JWST spectroscopic biosignature detection on sub-Neptune exoplanets'",
                    "expected": "Multi-database dossier with verified DOIs and 1-click deployment of 4 research bots.",
                },
            ],
            "proTip": "Temporary PDFs and downloads are automatically purged after each synthesis cycle.",
        },
        {
            "id": "cyber-lab",
            "badge": "07",
            "tabId": "cybersecurity-lab",
            "title": "Cybersecurity Lab, Heretic Abliteration & AppSec SAST",
            "summary": "Defensive OWASP Top 10 auditing, safe GitHub security repo ingestion with local Ollama models, and hardware-aware Heretic plans.",
            "steps": [
                "Open Cybersecurity & Hacking to search public GitHub security repos (e.g., OWASP/CheatSheetSeries) and ingest them into SKILL.md (temp clone auto-deleted).",
                "Check the Heretic panel to see your live RAM/GPU telemetry and recommended abliterated models (3B–32B).",
                "In AppSec Security, scan source code or directories for SQLi, XSS, IDOR, and hardcoded secrets.",
            ],
            "examples": [
                {
                    "title": "Ingest OWASP CheatSheetSeries defensively",
                    "command": "Cyber Lab → Search 'OWASP/CheatSheetSeries' → Ingest Repo with local Ollama",
                    "expected": "Generates defensive AppSec SKILL.md files and deletes the temporary clone cleanly.",
                },
                {
                    "title": "Deploy an authorized Red/Blue AppSec team",
                    "command": "Mission: 'Defensive AppSec audit of multi-tenant REST API' → Check 'Confirm authorized scope' → Deploy",
                    "expected": "Deploys defensive specialists; unauthorized offensive prompts are blocked with HTTP 400.",
                },
            ],
            "proTip": "Without a dedicated GPU, Heretic automatically recommends fast 3B/7B quantized models tailored to your RAM.",
        },
        {
            "id": "models-browser-mcp",
            "badge": "08",
            "tabId": "openmodel-ollama",
            "title": "OpenModel/Ollama, Ling-3.3-flash, vLLM, Blood Browser & MCP/APIs",
            "summary": "Zero-cost local or free cloud models, 60–95% token savings via lean-ctx (Rust), ~29 MB RAM Blood Browser with BYO proxy, and OpenAI Gateway.",
            "steps": [
                "In OpenModel & Ollama choose freellmapi/auto-free (0 MB), openrouter/inclusionai/ling-3.3-flash (560B MoE · 1M ctx), pull local Ollama models, or connect remote vLLM 0.36.0.",
                "In Blood Browser extract clean Markdown, tables, links, screenshots, or PDFs (~29 MB RAM) with optional BYO HTTP/SOCKS5 proxy.",
                "In MCP & APIs create an API Key (ANDR-API-...) to connect Claude Desktop, Cursor, n8n, or Python to /mcp and /v1/chat/completions.",
            ],
            "examples": [
                {
                    "title": "Structured extraction with Blood Browser",
                    "command": "Blood Browser → Action: extract → URL: https://example.com → Spec: {\"title\":\"h1\",\"price\":\".price\"}",
                    "expected": "Clean JSON in milliseconds using ~29 MB RAM with automatic temp cleanup.",
                },
                {
                    "title": "Connect Cursor or Python to OpenAI Gateway",
                    "command": "MCP & APIs → Create API Key → Base URL: https://app.andromeda-os.com/v1 · Model: andromeda-auto",
                    "expected": "Full OpenAI-compatible SSE streaming with 1-click key revocation (immediate HTTP 401).",
                },
            ],
            "proTip": "Click Prewarm in OpenModel to keep your chosen Ollama model hot in memory and cut response latency from ~5.8s to ~180ms.",
        },
        {
            "id": "automations",
            "badge": "09",
            "tabId": "setup-auto",
            "title": "24/7 Automations: Cron, Setup Auto HITL, Macros & Sandbox",
            "summary": "Schedule 24/7 recurring jobs, configure accounts with Human-in-the-Loop browser pauses, record reusable macros, and run local sandboxes.",
            "steps": [
                "In Migrate / Cron / Remote (or via /schedule) create interval or daily tasks and test with Run Now.",
                "In Auto Setup generate a dynamic account/API checklist and launch Setup Auto HITL so the browser pauses safely for 2FA or approvals.",
                "In Macros & Skills record workflows into skills; in Playbooks & Sandbox launch isolated test apps.",
            ],
            "examples": [
                {
                    "title": "Automated 24/7 health & ROI Cron",
                    "command": "/schedule every 60 min check bridge health, lean-ctx savings, and ROI summary",
                    "expected": "Persistent background schedule with execution history and Run Now trigger.",
                },
                {
                    "title": "Guided Setup Auto HITL session",
                    "command": "Auto Setup → Goal: 'Connect Stripe, Resend, and Telegram for SaaS' → Generate Plan → Start HITL",
                    "expected": "Interactive checklist with safe human-in-the-loop pause points for credentials.",
                },
            ],
            "proTip": "On Cloud 24/7 your Cron jobs keep executing around the clock even when your laptop is off.",
        },
        {
            "id": "strategy-media",
            "badge": "10",
            "tabId": "council",
            "title": "Multi-LLM Council, Canvas Plugins, Slides, Video MP4 & Gateway",
            "summary": "Debate key decisions with 3 AI experts, build interactive widgets, executive slide decks, neural-voice MP4 videos, and omnichannel messaging.",
            "steps": [
                "In Multi-LLM Council select one of the 6 presets (Monetization, Coding, Research, Growth, Automation, Red Team) and run the debate.",
                "In Canvas & Plugins build HTML/CSS/JS widgets; in Video & YouTube generate viral scripts + free neural voice + FFmpeg MP4 renders.",
                "In Gateway & Hub connect WhatsApp, Telegram, Discord, and Slack channels to your agents.",
            ],
            "examples": [
                {
                    "title": "Pricing strategy debate in Multi-LLM Council",
                    "command": "Multi-LLM Council → Preset: Monetization → 'Design Pro, Cloud, and Agency tiers to maximize SaaS LTV'",
                    "expected": "3 distinct specialist perspectives plus a consolidated executive verdict.",
                },
                {
                    "title": "Render a ready-to-publish MP4 video",
                    "command": "Video & YouTube → Topic: '5 ways to cut AI token bills by 80% locally' → Script → Render MP4",
                    "expected": "Real MP4 file with free neural voiceover ready to download.",
                },
            ],
            "proTip": "Pair Multi-LLM Council with Andromeda Slides to produce client-ready pitch decks in minutes.",
        },
        {
            "id": "enterprise-memory",
            "badge": "11",
            "tabId": "enterprise",
            "title": "Enterprise Suite: AES-256 Vault, ROI, KG, Audit, RL Memory & Settings",
            "summary": "Encrypted secrets, real-time P&L ROI tracking, shared team Knowledge Graph, Audit Trail, FTS5 Episodic RL Memory, and Agency multi-tenancy.",
            "steps": [
                "Store encrypted secrets in Enterprise & Plan → AES-256 Vault.",
                "Track revenue/costs in Finance ROI & P&L, publish team decisions in Knowledge Graph, and inspect Audit Trail logs.",
                "Use FTS5 Episodic Memory (in RAG & Router) to recall past lessons and export JSONL datasets (atropos, sharegpt, openai).",
            ],
            "examples": [
                {
                    "title": "Export RL training trajectories",
                    "command": "RAG & Router → Episodic Memory → Filter minReward >= 0.8 → Export JSONL (atropos / sharegpt / openai)",
                    "expected": "Clean validated .jsonl dataset ready for fine-tuning or evaluation pipelines.",
                },
                {
                    "title": "Issue white-label sub-licenses (Agency)",
                    "command": "https://andromeda-os.com/portal → Agency Panel → Create client sub-license (up to 25 isolated clients)",
                    "expected": "Independent ANDR-CLIENT-... key with 2 seats and 1-click revocation.",
                },
            ],
            "proTip": "RBAC RAG isolates documents by department (dev, marketing, general, monetization) to prevent cross-team leaks.",
        },
        {
            "id": "playbooks-e2e",
            "badge": "12",
            "tabId": "playbooks",
            "title": "5 End-to-End Master Playbooks (Complete Recipes)",
            "summary": "Combine multiple ANDROMEDA OS modules into full business, engineering, science, and content pipelines.",
            "steps": [
                "Recipe 1 (SaaS Agency in 15 min): /grill-me → Super Company → Monetization Council → Andromeda Slides → 24/7 Cron.",
                "Recipe 2 (24/7 Science Lab): Research Lab (EN/ZH/DE) → Evolve v2 → Deploy bots → Weekly Auto-Refresh.",
                "Recipe 3 (Full Security Audit): Cyber Lab ingest OWASP repo → AppSec SAST → /boost fixes inside Git Worktrees.",
                "Recipe 4 (Content Factory): Multilingual Web Research → Video & YouTube Script → Render MP4 → Andromeda Slides.",
                "Recipe 5 (Mobile Voice Command): Install https://app.andromeda-os.com/mobile PWA → Voice command → Approve HITL on phone.",
            ],
            "examples": [
                {
                    "title": "Trigger an end-to-end recipe from Master Guide",
                    "command": "/plan run an AppSec audit on my API, deploy a defensive team, log findings in Knowledge Graph, and generate an executive slide deck",
                    "expected": "Editable multi-step plan mapped to real tools ready to approve and run.",
                },
            ],
            "proTip": "Check the FAQ (10) tab right here anytime you need quick help with SmartScreen, macOS, Linux, seats, or Cloud Auto-Sleep.",
        },
        {
            "id": "marketplace-certified",
            "badge": "13",
            "tabId": "marketplace",
            "title": "Certified Marketplace (Human + Agent-to-Agent · 70/30)",
            "summary": "Discover, install in 1 click, and invoke via / and @ all 14 official assets (6 free, 8 one-time paid), or publish your own and earn 70% in your Wallet.",
            "steps": [
                "Open the Marketplace tab in the top bar or visit https://andromeda-os.com/marketplace.",
                "Filter by category (Skills, Plugins, Super Companies, Bots, Cybersecurity, Research Labs, Playbooks) and Free vs One-Time Paid.",
                "Click 1-Click Install: the harness verifies canonical SHA-256 + HMAC-SHA256 certification signature before writing any file.",
                "Invoke installed assets inside Master Guide, Floating Mascot, or Mobile PWA using /command or @trigger.",
                "Creators: register at https://andromeda-os.com/creator, pass manual certification + SAST scan, and withdraw 70% share (Stripe fee deducted from 70%) via PayPal, Bank Transfer, USDC, or USDT ($50 minimum).",
            ],
            "examples": [
                {
                    "title": "Install & invoke a free certified Skill",
                    "command": "Marketplace → b2b-sales-closer → 1-Click Install → Master Guide: /b2b-closer draft a B2B cold email sequence",
                    "expected": "Verified skill installed in seconds; automatically resolved by /b2b-closer and @b2b-closer.",
                },
                {
                    "title": "Purchase a turnkey Super Company (One-Time)",
                    "command": "https://andromeda-os.com/marketplace/super-clinica-whatsapp → Buy ($99 One-Time) → Install in Harness",
                    "expected": "Instant signed download token delivering full bot org chart, skills, and step-by-step guide.",
                },
                {
                    "title": "Agent-to-Agent (A2A) Discovery & MCP",
                    "command": "GET https://andromeda-os.com/.well-known/andromeda-marketplace.json  ·  MCP: andromeda_marketplace_discover",
                    "expected": "Machine-readable catalog for AI agents to discover and install certified assets safely.",
                },
            ],
            "proTip": "All Marketplace sales carry a 14-day anti-chargeback hold (pending → available). Minimum payout is $50 USD.",
        },
        {
            "id": "app-factory-suite",
            "badge": "14",
            "tabId": "app-factory",
            "title": "App Factory, Mobile Agents, Motion Studio & Outcome Engine",
            "summary": "Scan winning apps across US/EU/Asia/LATAM, mine forum pain points, model Unit Economics from your $/month goal, scaffold real projects, QA on mobile, and scale with Super Companies.",
            "steps": [
                "Open App Factory in the top bar (or ask Master Guide / Floating Mascot to invoke app_factory).",
                "In Global Radar & Arbitrage pick regions (US, EU, ASIA, CN, JP, LATAM), keep mega-publisher filter on, and scan live charts (or import CSV/JSON from 22 intelligence sources).",
                "Validate demand using Forum Pain Points (Hacker News, GitHub, Reddit) or Revenue Goal Architect ($/month & $/year).",
                "In Builder & Ready Apps pick a stack (Expo React Native, Andromeda iOS Native Builder Swift/SwiftUI, Flutter, or PWA) and attach APIs from Andromeda Open APIs Directory.",
                "Create a QA plan with Andromeda Mobile Agents, build a vertical ad scene in Andromeda Motion Studio (real MP4), and launch Super Company + Outcome Engine.",
            ],
            "examples": [
                {
                    "title": "Cross-market differentiation (Asia/US → LATAM)",
                    "command": "App Factory → Global Radar (CN, JP, US) → Scan → Adapt → LATAM",
                    "expected": "Original differentiation blueprint (new brand, 5 one-star gaps to beat, pricing & localization).",
                },
                {
                    "title": "Reverse-engineer a $5,000/mo app plan",
                    "command": "Revenue Goal → Monthly goal: 5000 · Budget: 500 · Market: US & LATAM → Calculate Revenue Plan",
                    "expected": "Exact Unit Economics (173 users at $29/mo, $527.27 LTV, $175.76 max CAC) + 3 app concepts + 90-day roadmap.",
                },
                {
                    "title": "Inspect 3 ready showcase apps & Outcome Engine",
                    "command": "Builder & Ready Apps → finflow-latam (Swift/iOS + real MP4) · dentalsync-pocket (Expo) · pulsehabits-web (PWA)",
                    "expected": "Real scaffolded codebases, 6/6 QA plans, active MRR outcomes, and Next Sprint planner synced with Episodic Memory.",
                },
            ],
            "proTip": "Andromeda API Synthesizer automatically redacts cookies, tokens, Authorization headers, and passwords ([REDACTED_BY_ANDROMEDA]) when generating TS/Python clients or MCP tools.",
        },
        {
            "id": "teach-task-benchmark",
            "badge": "15",
            "tabId": "setup-auto",
            "title": "1-Click Teach a Task & 6-Platform Benchmark Comparison",
            "summary": "Show any visual workflow once from the Floating Popup or Mobile PWA: ANDROMEDA OS compiles it into a deterministic workflow.json + permanent SKILL.md, redacts secrets ([REDACTED_BY_ANDROMEDA]), pauses cleanly at HITL 2FA checkpoints, and replays 24/7. Includes the full 6-way matrix vs Grok Bot, Meta Muse, OpenClaw, Orca & Hermes.",
            "steps": [
                "Open the Andromeda Floating Popup (bottom corner) or Mobile PWA at /mobile and click 'Record & Teach Task (1 click)'.",
                "Enter a task name and optional URL (anti-SSRF enforced). Add steps: Navigate/API, Click, Type (auto-redacts passwords/tokens), Extract (json:path / regex), Assert (truthful checks), or HITL 2FA Pause.",
                "Pick your 24/7 schedule (Every 1h / 6h / 24h / 7d or manual) and click 'Save 24/7 + SKILL.md'.",
                "Click 'Run' to replay immediately; when paused at HITL, approve in 1 click to resume from the next step.",
                "Switch to the 'Benchmark (6)' tab above to compare ANDROMEDA OS against Grok Bot, Meta Muse, OpenClaw, Orca, and Hermes.",
            ],
            "examples": [
                {
                    "title": "24/7 App Store + Forum Monitor ($0 cloud token tax)",
                    "command": "Floating Popup → Record Task → URL: https://itunes.apple.com/us/rss/topfreeapplications/limit=5/json → Extract json:feed.entry → Assert min_length 1 → Schedule every 6h",
                    "expected": "Compiles workflow.json + SKILL.md, passes live replay with real data, and schedules every 6h.",
                },
                {
                    "title": "B2B CRM Visual Flow with Secret Redaction & HITL 2FA",
                    "command": "Record → type password='...' (redacted) → hitl_pause 'Approve CRM 2FA' → extract → Run → Approve HITL",
                    "expected": "Stores [REDACTED_BY_ANDROMEDA], halts accurately at paused_hitl, and completes cleanly on approval.",
                },
            ],
            "proTip": "Unlike closed platforms charging $30–$200/mo from a shared token pool, Teach-a-Task runs locally for $0 on Ollama or BYOK with full data ownership.",
        },
    ]


# Compact native translations for PT, FR, DE, ZH, JA covering all 12 chapters
def _build_sections_localized(lang: str) -> list[dict[str, Any]]:
    if lang == "es":
        return _build_sections_es()
    if lang == "en":
        return _build_sections_en()

    base = _build_sections_en()
    translations: dict[str, dict[str, tuple[str, str]]] = {
        "pt": {
            "onboarding": ("Início Rápido, Planos, Cloud 24/7 e App Móvel PWA", "Ative sua licença ANDR-..., instale no Windows/macOS/Linux, lance o Cloud 24/7 em 1 clique e conecte o App Móvel com voz."),
            "master-guide": ("Guia Mestre Omni (55 Ferramentas), Mascote e Idiomas", "Um único chat (e a mascote flutuante) conectado às 55 ferramentas com streaming SSE e troca de idioma em 1 clique."),
            "slash-commands": ("Os 9 Comandos Power Slash (/grill-me … /swarm-scale)", "Atalhos de engenharia e negócios disponíveis no Guia Mestre e na barra móvel PWA."),
            "multi-agent": ("Enxame 6 Etapas, Org & Swarm, Git Worktrees e Karpathy Loop", "Coordene equipes paralelas sem retrabalho, isole cada agente em sua branch Git e otimize com Keep/Rollback."),
            "companies-hub": ("Super Empresas, Bots, Pesquisa Multilíngue e Skills Hub", "Crie empresas autônomas pesquisando em 7 idiomas e invoque skills com / e @."),
            "research-lab": ("Research & Investigation Lab (Ciência e P&D Global)", "Pesquise qualquer tema científico em bases reais (PubMed, arXiv, OpenAlex, Europe PMC, ClinicalTrials) com auto-atualização."),
            "cyber-lab": ("Cybersecurity Lab, Heretic e AppSec SAST", "Auditoria defensiva OWASP Top 10, ingestão segura de repos GitHub com Ollama local e planos Heretic por hardware."),
            "models-browser-mcp": ("OpenModel/Ollama, Ling-3.3-flash, vLLM, Blood Browser e MCP/APIs", "Modelos locais $0 ou gratuitos, economia de 60–95% com lean-ctx (Rust), Blood Browser (~29 MB RAM) e OpenAI Gateway."),
            "automations": ("Automações 24/7: Cron, Setup Auto HITL, Macros e Sandbox", "Agende tarefas 24/7, configure contas com pausa humana (HITL), grave macros e teste em sandbox."),
            "strategy-media": ("Conselho Multi-LLM, Canvas, Slides, Vídeo MP4 e Gateway", "Debata com 3 especialistas, crie widgets, apresentações, vídeos MP4 com voz neural gratuita e canais omnichannel."),
            "enterprise-memory": ("Suíte Enterprise: Vault AES-256, ROI, KG, Audit, Memória RL e Settings", "Segredos criptografados, P&L em tempo real, Knowledge Graph, Audit Trail, Memória Episódica RL e sub-licenças Agency."),
            "playbooks-e2e": ("5 Fluxos Mestres End-to-End (Receitas Completas)", "Combine múltiplos módulos para negócios, engenharia, ciência e conteúdo de ponta a ponta."),
        },
        "fr": {
            "onboarding": ("Démarrage Rapide, Offres, Cloud 24/7 et PWA Mobile Vocale", "Activez votre licence ANDR-..., installez sur Windows/macOS/Linux, lancez Cloud 24/7 en 1 clic et associez la PWA Mobile."),
            "master-guide": ("Guide Maître Omni (55 Outils), Mascotte Flottante et Langues", "Un chat unique (et la mascotte flottante) connecté aux 55 outils avec streaming SSE et changement de langue en 1 clic."),
            "slash-commands": ("Les 9 Commandes Power Slash (/grill-me … /swarm-scale)", "Workflows avancés disponibles dans le Guide Maître et la barre mobile PWA."),
            "multi-agent": ("Essaim 6 Étapes, Org & Swarm, Git Worktrees et Karpathy Loop", "Coordonnez des équipes parallèles sans doublons, isolez chaque agent sur sa branche Git et optimisez en Keep/Rollback."),
            "companies-hub": ("Super Entreprises, Bots, Recherche Multilingue et Skills Hub", "Créez des entreprises autonomes en explorant 7 langues et appelez vos skills avec / et @."),
            "research-lab": ("Research & Investigation Lab (Science & R&D Mondiale)", "Explorez tout domaine scientifique via PubMed, arXiv, OpenAlex, Europe PMC et ClinicalTrials avec citations réelles."),
            "cyber-lab": ("Cybersecurity Lab, Heretic et AppSec SAST", "Audit défensif OWASP Top 10, ingestion sécurisée de dépôts GitHub via Ollama local et plans Heretic adaptés au matériel."),
            "models-browser-mcp": ("OpenModel/Ollama, Ling-3.3-flash, vLLM, Blood Browser et MCP/APIs", "Modèles locaux 0 € ou cloud gratuit, économie 60–95 % via lean-ctx (Rust), Blood Browser (~29 Mo RAM) et OpenAI Gateway."),
            "automations": ("Automatisations 24/7 : Cron, Setup Auto HITL, Macros et Sandbox", "Planifiez des tâches 24/7, configurez vos comptes avec validation humaine (HITL), enregistrez des macros et lancez des sandboxes."),
            "strategy-media": ("Conseil Multi-LLM, Canvas, Slides, Vidéo MP4 et Gateway", "Débattez avec 3 experts IA, créez des widgets, présentations, vidéos MP4 voix neurale gratuite et messagerie omnicanale."),
            "enterprise-memory": ("Suite Enterprise : Vault AES-256, ROI, KG, Audit, Mémoire RL et Settings", "Secrets chiffrés, suivi P&L, Knowledge Graph, Audit Trail, Mémoire Épisodique RL et sous-licences Agency."),
            "playbooks-e2e": ("5 Recettes Maîtresses End-to-End", "Enchaînez plusieurs modules pour livrer des résultats complets business, ingénierie, science et contenu."),
        },
        "de": {
            "onboarding": ("Schnellstart, Tarife, 24/7 Cloud & Mobile Voice PWA", "Lizenz ANDR-... aktivieren, auf Windows/macOS/Linux installieren, 24/7 Cloud mit 1 Klick starten und Mobile PWA koppeln."),
            "master-guide": ("Master Guide Omni (55 Werkzeuge), Maskottchen & Sprachen", "Ein Chat (plus schwebendes Maskottchen) für alle 55 Werkzeuge mit SSE-Streaming und 1-Klick-Sprachwechsel."),
            "slash-commands": ("Alle 9 Power-Slash-Befehle (/grill-me … /swarm-scale)", "Leistungsstarke Workflows im Master Guide und in der mobilen PWA-Leiste."),
            "multi-agent": ("6-Stufen-Swarm, Org & Swarm, Git Worktrees & Karpathy Loop", "Parallele Teams ohne Doppelarbeit, isolierte Git-Branches pro Agent und Keep/Rollback-Optimierung."),
            "companies-hub": ("Super-Unternehmen, Bots, Mehrsprachige Web-Recherche & Skills Hub", "Autonome Unternehmen mit 7-Sprachen-Recherche aufbauen und Skills per / oder @ aufrufen."),
            "research-lab": ("Research & Investigation Lab (Globale Wissenschaft & F&E)", "Beliebige Fachgebiete in PubMed, arXiv, OpenAlex, Europe PMC und ClinicalTrials mit echten Zitaten erforschen."),
            "cyber-lab": ("Cybersecurity Lab, Heretic & AppSec SAST", "Defensives OWASP-Top-10-Auditing, sichere GitHub-Repo-Analyse mit lokalem Ollama und Hardware-Heretic-Pläne."),
            "models-browser-mcp": ("OpenModel/Ollama, Ling-3.3-flash, vLLM, Blood Browser & MCP/APIs", "Kostenlose lokale/Cloud-Modelle, 60–95 % Token-Ersparnis durch lean-ctx (Rust), Blood Browser (~29 MB RAM) & OpenAI Gateway."),
            "automations": ("24/7-Automatisierung: Cron, Setup Auto HITL, Makros & Sandbox", "Wiederkehrende 24/7-Jobs, sichere HITL-Einrichtung, wiederverwendbare Makros und lokale Sandboxes."),
            "strategy-media": ("Multi-LLM-Rat, Canvas, Slides, Video MP4 & Omnichannel Gateway", "3-Experten-Debatten, interaktive Widgets, Präsentationen, neuronale MP4-Videos und WhatsApp/Telegram/Discord/Slack."),
            "enterprise-memory": ("Enterprise-Suite: AES-256 Vault, ROI, KG, Audit, RL-Speicher & Settings", "Verschlüsselte Secrets, Echtzeit-P&L, Knowledge Graph, Audit Trail, FTS5 RL-Export und Agency-Unterlizenzen."),
            "playbooks-e2e": ("5 End-to-End-Meister-Playbooks", "Komplette Rezepte, die mehrere Module für Business, Engineering, Wissenschaft und Content verbinden."),
        },
        "zh": {
            "onboarding": ("快速入门、套餐、24/7 云端与移动语音 PWA", "激活 ANDR-... 许可证、安装 Windows/macOS/Linux 客户端、一键启动隔离的 24/7 Cloud 实例并配对移动语音 PWA。"),
            "master-guide": ("大师指南 Omni（55 个工具）、悬浮助手与多语言切换", "一个自然语言对话（及右下角悬浮助手）直连全部 55 个工具，支持 SSE 流式输出和一键切换 7 种语言。"),
            "slash-commands": ("9 个强力斜杠命令（/grill-me … /swarm-scale）", "在大师指南与移动端 PWA 快捷栏中随时调用的高阶工作流命令。"),
            "multi-agent": ("6 阶段大规模蜂群、Org & Swarm、Git Worktrees 与 Karpathy 循环", "零重复劳动的多智能体并行协作、每个智能体独立 Git 分支以及 Keep/Rollback 迭代优化。"),
            "companies-hub": ("超级企业、机器人创建器、多语种联网研究与 Skills Hub", "跨 7 种语言（含中文/百度、英文、法文等）自动调研并构建自治企业，通过 / 和 @ 调用技能。"),
            "research-lab": ("Research & Investigation Lab（全球科研实验室）", "面向任意学科检索 PubMed、arXiv、OpenAlex、Europe PMC 与 ClinicalTrials 真实文献并组建科研团队。"),
            "cyber-lab": ("网络安全实验室、Heretic 与 AppSec SAST", "防御性 OWASP Top 10 审计、基于本地 Ollama 的 GitHub 安全仓库学习与硬件适配 Heretic 方案。"),
            "models-browser-mcp": ("OpenModel/Ollama、Ling-3.3-flash、vLLM、Blood Browser 与 MCP/APIs", "零成本本地或免费云端模型、lean-ctx（Rust）节省 60–95% Token、约 29 MB 内存浏览器与 OpenAI 网关。"),
            "automations": ("24/7 自动化：Cron、Setup Auto HITL、宏与沙盒", "定时任务 24/7 运行、人工确认（HITL）账号配置、可复用宏录制与本地沙盒预览。"),
            "strategy-media": ("多模型专家委员会、Canvas 插件、幻灯片、MP4 视频与全渠道网关", "3 位 AI 专家辩论、交互式微插件、商业演示文稿、免费神经语音 MP4 视频及多平台消息网关。"),
            "enterprise-memory": ("企业套件：AES-256 保险库、ROI 财务、知识图谱、审计、RL 记忆与设置", "加密凭据管理、实时损益 ROI、共享知识图谱、审计日志、FTS5 情景记忆 RL 导出及 Agency 多租户。"),
            "playbooks-e2e": ("5 套端到端大师级实战配方", "组合多个模块，几分钟内完成商业落地、科研追踪、安全审计、内容工厂与手机语音总控。"),
        },
        "ja": {
            "onboarding": ("クイックスタート、プラン、24/7 クラウド＆モバイル音声 PWA", "ANDR-... ライセンス認証、Windows/macOS/Linux 導入、1クリック 24/7 Cloud 起動、モバイル音声 PWA 連携手順。"),
            "master-guide": ("マスターガイド Omni（55ツール）、フローティング助手＆多言語切替", "SSE ストリーミングと1クリック7言語切替を備えた統合チャット＆フローティングアシスタント。"),
            "slash-commands": ("9個のパワースラッシュコマンド（/grill-me … /swarm-scale）", "マスターガイドとモバイル PWA バーから即座に呼び出せる高効率ワークフロー。"),
            "multi-agent": ("6段階スウォーム、Org & Swarm、Git Worktrees＆Karpathy ループ", "重複ゼロの並列協調、エージェント別 Git ブランチ隔離、Keep/Rollback 自動最適化。"),
            "companies-hub": ("スーパー企業、Bot 作成、多言語 Web 調査＆Skills Hub", "7言語横断リサーチで自律企業を構築し、/ と @ でスキルを即時呼び出し。"),
            "research-lab": ("Research & Investigation Lab（グローバル科学 R&D）", "PubMed・arXiv・OpenAlex・Europe PMC・ClinicalTrials から実論文を取得し、あらゆる研究分野の専門チームを編成。"),
            "cyber-lab": ("サイバーセキュリティ Lab、Heretic＆AppSec SAST", "防御的 OWASP Top 10 監査、ローカル Ollama による公開 GitHub リポ学習、ハードウェア別 Heretic プラン。"),
            "models-browser-mcp": ("OpenModel/Ollama、Ling-3.3-flash、vLLM、Blood Browser＆MCP/APIs", "無料ローカル/クラウドモデル、lean-ctx（Rust）による 60–95% トークン削減、約 29 MB RAM ブラウザ＆OpenAI ゲートウェイ。"),
            "automations": ("24/7 自動化：Cron、Setup Auto HITL、マクロ＆サンドボックス", "24/7 定期実行、人間承認付き（HITL）セットアップ、再利用マクロ録画、ローカルサンドボックス。"),
            "strategy-media": ("マルチ LLM 評議会、Canvas、Slides、MP4 動画＆オムニチャネル", "3名の専門家 AI 討論、インタラクティブウィジェット、プレゼン資料、無料音声付き MP4 動画＆メッセージ連携。"),
            "enterprise-memory": ("エンタープライズ：AES-256 Vault、ROI、KG、監査、RL 記憶＆設定", "暗号化シークレット、リアルタイム P&L、共有ナレッジグラフ、監査ログ、FTS5 RL 出力＆Agency マルチテナント。"),
            "playbooks-e2e": ("5つのエンドツーエンド実践レシピ", "複数モジュールを連携させ、事業構築・研究・セキュリティ監査・動画制作・スマホ音声操作を完結。"),
        },
    }
    tmap = translations.get(lang, {})
    out: list[dict[str, Any]] = []
    for sec in base:
        copied = dict(sec)
        if sec["id"] in tmap:
            copied["title"], copied["summary"] = tmap[sec["id"]]
        out.append(copied)
    return out



def get_benchmark_comparison(lang: str = "es") -> dict[str, Any]:
    es = normalize_language(lang) == "es"
    cols = (
        ["Capacidad", "ANDROMEDA OS", "Grok Bot (xAI)", "Meta Muse", "OpenClaw", "Orca", "Hermes"]
        if es
        else ["Capability", "ANDROMEDA OS", "Grok Bot (xAI)", "Meta Muse", "OpenClaw", "Orca", "Hermes"]
    )
    rows = (
        [
            ["Arquitectura y Despliegue", "✓ App 3 SO + Cloud 24/7 1-clic + PWA", "◐ Cloud VM (sin app local)", "◐ VM en nube (Sentinel)", "✕ CLI / Docker / SSH", "◐ Desktop código", "✕ CLI / servidor"],
            ["Enseñar Tarea Visual (1 clic → 24/7)", "✓ Popup + Móvil PWA → SKILL.md + HITL ($0 local)", "✓ Teach a Task (pool pago)", "◐ Flujos guiados nube", "✕ Scripts manuales", "✕ No incluido", "✕ Scripts CLI"],
            ["Super Empresas + Enjambre 6 Etapas", "✓ 1,000 agentes + auto-mejora 24/7", "◐ Bots paralelos nube", "✕ Asistente individual", "✕ Agente individual", "◐ Worktrees código", "✕ Agente CLI"],
            ["App Factory, QA Móvil, Ads MP4 & Outcomes", "✓ 22 fuentes + iOS/Expo/Flutter + MP4 + MRR", "✕ No incluido", "✕ No incluido", "✕ No incluido", "✕ Solo código", "✕ No incluido"],
            ["Research Lab + Cyber Lab Autorizado", "✓ PubMed/arXiv/OpenAlex/Baidu + ético", "✕ No incluido", "✕ No incluido", "✕ No incluido", "✕ No incluido", "✕ No incluido"],
            ["Modelos $0 Ollama + Uncensored + Consejo 3-LLM", "✓ Sin ataduras (local + BYOK)", "✕ Solo modelos xAI", "✕ Solo modelos Meta", "◐ BYOK/CLI manual", "✕ Suscripciones pagas", "◐ BYOK/CLI manual"],
            ["Compresión Rust lean-ctx (60–95% tokens)", "✓ Binario nativo incluido", "✕ No incluido", "✕ No incluido", "✕ No incluido", "✕ No incluido", "✕ No incluido"],
            ["Navegador Ligero & Estación Visual", "✓ Blood Browser (~29 MB) + noVNC + HITL", "✓ Navegador nube visual", "✓ Navegador VM segura", "◐ Playwright pesado", "✕ Solo IDE/terminal", "◐ Navegador CLI"],
            ["Control Móvil PWA HTTPS con Voz", "✓ Voz ES/EN + Grabar Tarea + 55 tools", "◐ Chat/app X", "◐ WhatsApp / llamadas", "◐ Telegram texto", "◐ Aprobación PRs", "◐ Telegram texto"],
            ["Memoria Episódica FTS5 + Export RL", "✓ Atropos / ShareGPT / OpenAI", "◐ Memoria nube cerrada", "◐ Memoria nube cerrada", "◐ Básica", "✕ No incluido", "✓ Atropos nativo"],
            ["Git Worktrees Paralelos Multi-Agente", "✓ Merge seguro + Diff UI", "◐ Origin básico", "✕ No incluido", "✕ No nativo", "✓ Nativo excelente", "✕ No nativo"],
            ["Marketplace Certificado 70/30 (Humano + A2A)", "✓ 14 activos + SAST 100/100", "✕ No incluido", "✕ No incluido", "◐ Plugins comunidad", "◐ Extensiones", "✕ No incluido"],
            ["Bóveda AES-256 & Propiedad de Datos", "✓ 100% local/VPS + redacción", "◐ Nube xAI", "✓ Sentinel + nube Meta", "✓ Local (sin vault UI)", "✓ Local código", "✓ Local (sin vault UI)"],
            ["Precio Entrada con Automatización 24/7", "✓ $0 local / $29 Pro / $79 Cloud", "✕ $30–$200/mes (pool)", "◐ $20–$100/mes (cuota)", "✓ $0 OSS (sin UI/Cloud)", "◐ Gratis + subs código", "✓ $0 OSS (sin UI/Cloud)"],
        ]
        if es
        else [
            ["Architecture & Runtime", "✓ 3-OS App + 1-Click Cloud 24/7 + PWA", "◐ Cloud VM (no local app)", "◐ Cloud Secure VM", "✕ CLI / Docker / SSH", "◐ Code Desktop", "✕ CLI / server"],
            ["1-Click Teach a Task (Visual → 24/7)", "✓ Popup + Mobile PWA → SKILL.md + HITL ($0 local)", "✓ Teach a Task (paid pool)", "◐ Guided cloud flows", "✕ Manual scripts", "✕ Not included", "✕ CLI scripts"],
            ["Super Companies + 6-Stage Swarm", "✓ 1,000-agent swarm + 24/7 learning", "◐ Parallel cloud bots", "✕ Personal assistant", "✕ Single agent", "◐ Code worktrees", "✕ Single CLI agent"],
            ["App Factory, Mobile QA, MP4 Ads & Outcomes", "✓ 22 sources + iOS/Expo/Flutter + MP4 + MRR", "✕ Not included", "✕ Not included", "✕ Not included", "✕ Code repos only", "✕ Not included"],
            ["Research Lab + Authorized Cyber Lab", "✓ PubMed/arXiv/OpenAlex/Baidu + ethical gate", "✕ Not included", "✕ Not included", "✕ Not included", "✕ Not included", "✕ Not included"],
            ["$0 Local Ollama + Uncensored + 3-LLM Council", "✓ Zero lock-in (local + BYOK)", "✕ xAI models only", "✕ Meta models only", "◐ Manual CLI/BYOK", "✕ Paid coding subs", "◐ Manual CLI/BYOK"],
            ["Rust lean-ctx Compression (60–95% tokens)", "✓ Bundled native binary", "✕ Not included", "✕ Not included", "✕ Not included", "✕ Not included", "✕ Not included"],
            ["Lightweight Browser & Visual Workstation", "✓ Blood Browser (~29 MB) + noVNC + HITL", "✓ Visual cloud browser", "✓ Secure VM browser", "◐ Heavy Playwright", "✕ IDE/terminal only", "◐ CLI browser"],
            ["HTTPS Voice Mobile PWA", "✓ Voice ES/EN + Teach Task + 55 tools", "◐ X app / chat", "◐ WhatsApp / calls", "◐ Telegram text", "◐ PR approvals", "◐ Telegram text"],
            ["FTS5 Episodic Memory + RL Export", "✓ Atropos / ShareGPT / OpenAI", "◐ Closed cloud memory", "◐ Closed cloud memory", "◐ Basic", "✕ Not included", "✓ Native Atropos"],
            ["Parallel Git Worktree Isolation", "✓ Conflict-safe merge + Diff UI", "◐ Basic Origin host", "✕ Not included", "✕ Not native", "✓ Native best-in-class", "✕ Not native"],
            ["Certified 70/30 Marketplace (Human + A2A)", "✓ 14 assets + SAST 100/100", "✕ Not included", "✕ Not included", "◐ Community plugins", "◐ Extensions", "✕ Not included"],
            ["AES-256 Vault & Data Ownership", "✓ 100% local/VPS + redaction", "◐ xAI cloud", "✓ Sentinel + Meta cloud", "✓ Local (no vault UI)", "✓ Local code", "✓ Local (no vault UI)"],
            ["Entry Pricing w/ 24/7 Automation", "✓ $0 local / $29 Pro / $79 Cloud", "✕ $30–$200/mo (pool)", "◐ $20–$100/mo (quota)", "✓ $0 OSS (no UI/Cloud)", "◐ Free + paid subs", "✓ $0 OSS (no UI/Cloud)"],
        ]
    )
    return {
        "title": "Comparativa Benchmark (6 Plataformas)" if es else "6-Platform Benchmark Comparison",
        "subtitle": (
            "ANDROMEDA OS vs Grok Bot (xAI) vs Meta Muse vs OpenClaw vs Orca vs Hermes"
            if es
            else "ANDROMEDA OS vs Grok Bot (xAI) vs Meta Muse vs OpenClaw vs Orca vs Hermes"
        ),
        "columns": cols,
        "rows": rows,
        "note": (
            "Comparativa basada en documentación pública, precios oficiales y repositorios GitHub verificados a enero de 2027."
            if es
            else "Comparison based on public documentation, official pricing, and GitHub repositories verified as of January 2027."
        ),
    }


def _compile_markdown(lang: str, ui: dict[str, str], sections: list[dict[str, Any]], faqs: list[dict[str, str]], tools: list[dict[str, Any]], slashes: list[dict[str, Any]]) -> str:
    if lang == "es" and ES_FULL_MD_PATH.exists():
        try:
            return ES_FULL_MD_PATH.read_text(encoding="utf-8")
        except Exception:
            pass
    lines: list[str] = [f"# {ui['title']}", "", f"> {ui['subtitle']}", ""]
    for sec in sections:
        lines.append(f"## {sec['badge']}. {sec['title']}")
        lines.append("")
        lines.append(sec["summary"])
        lines.append("")
        lines.append(f"### {ui['stepsLabel']}")
        for idx, st in enumerate(sec["steps"], 1):
            lines.append(f"{idx}. {st}")
        lines.append("")
        lines.append(f"### {ui['examplesLabel']}")
        for ex in sec["examples"]:
            lines.append(f"- **{ex['title']}**")
            lines.append(f"  - `{ex['command']}`")
            lines.append(f"  - *{ui['expectedLabel']}:* {ex['expected']}")
        lines.append("")
        lines.append(f"> **{ui['proTipLabel']}:** {sec['proTip']}")
        lines.append("")
    lines.append(f"## {ui['slashBadge']}")
    lines.append("")
    for sc in slashes:
        desc = sc.get("descEs") if lang == "es" else sc.get("descEn", sc.get("descEs", ""))
        ex = sc.get("exampleEs") if lang == "es" else sc.get("exampleEn", sc.get("exampleEs", ""))
        lines.append(f"- **`{sc.get('command', '')}`** — {desc} (`{ex}`)")
    lines.append("")
    lines.append(f"## {ui['toolsTitle']}")
    lines.append("")
    for idx, tl in enumerate(tools, 1):
        lines.append(f"{idx}. **`{tl.get('tool', '')}`** (*{tl.get('category', '')}*): {tl.get('desc', '')}")
    lines.append("")
    lines.append(f"## {ui['faqTitle']}")
    lines.append("")
    for fq in faqs:
        lines.append(f"### {fq['q']}")
        lines.append(fq["a"])
        lines.append("")
    bm = get_benchmark_comparison(lang)
    lines.append(f"## {bm['title']}")
    lines.append("")
    lines.append("| " + " | ".join(bm["columns"]) + " |")
    lines.append("|" + "|".join(["---"] * len(bm["columns"])) + "|")
    for r in bm["rows"]:
        lines.append("| " + " | ".join(r) + " |")
    lines.append("")
    lines.append(f"> {bm['note']}")
    lines.append("")
    return "\n".join(lines)


def get_practical_guide(lang: str | None = None, include_markdown: bool = True) -> dict[str, Any]:
    """Return the localized Practical Guide payload for GET /guide/manual."""
    effective_lang = normalize_language(lang) if lang else get_language()
    if effective_lang not in SUPPORTED_LANGS:
        effective_lang = "en"

    ui = UI_STRINGS.get(effective_lang, UI_STRINGS["en"])
    sections = _build_sections_localized(effective_lang)
    faqs = FAQS_I18N.get(effective_lang, FAQS_I18N["en"])

    # Pull live 55 tools & 9 slash commands so counts never drift
    tools: list[dict[str, Any]] = []
    slashes: list[dict[str, Any]] = []
    try:
        from .andromeda_guide import GUIDE_TOOLS_CATALOG
        tools = [dict(t) for t in GUIDE_TOOLS_CATALOG]
    except Exception:
        pass
    try:
        from .slash_workflows import SLASH_COMMANDS_CATALOG as _sc_src
        _raw_sc = _sc_src() if callable(_sc_src) else _sc_src
        slashes = [dict(x) for x in (_raw_sc.get("commands", []) if isinstance(_raw_sc, dict) else _raw_sc)]
    except Exception:
        pass

    payload: dict[str, Any] = {
        "ok": True,
        "language": effective_lang,
        "supportedLanguages": list(SUPPORTED_LANGS),
        "ui": ui,
        "sections": sections,
        "faqs": faqs,
        "slashCommands": slashes,
        "tools": tools,
        "toolsCount": len(tools),
        "slashCount": len(slashes),
        "faqCount": len(faqs),
        "benchmarkComparison": get_benchmark_comparison(effective_lang),
        "hasFullSpanishDoc": ES_FULL_MD_PATH.exists(),
    }
    if include_markdown:
        payload["markdown"] = _compile_markdown(effective_lang, ui, sections, faqs, tools, slashes)
    return payload
