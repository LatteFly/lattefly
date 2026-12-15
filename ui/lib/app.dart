import 'package:lattefly_ui/l10n/generated/app_localizations.dart';
import 'package:lattefly_ui/theme/layout_metrics.dart';
import 'package:lattefly_ui/theme/ltf_theme_extension.dart';
import 'package:material_ui/material_ui.dart';

/// LatteFly 极薄桌面壳根组件（M1 骨架）。
/// 默认界面语言为简体中文，支持无硬编码动态切换英文。
class LatteFlyApp extends StatefulWidget {
  const LatteFlyApp({
    super.key,
    this.initialLocale = const Locale('zh'),
    this.metrics = const LayoutMetrics(),
  });

  final Locale initialLocale;
  final LayoutMetrics metrics;

  @override
  State<LatteFlyApp> createState() => _LatteFlyAppState();
}

class _LatteFlyAppState extends State<LatteFlyApp> {
  late Locale _locale;

  @override
  void initState() {
    super.initState();
    _locale = widget.initialLocale;
  }

  void _toggleLocale() {
    setState(() {
      _locale = _locale.languageCode == 'zh'
          ? const Locale('en')
          : const Locale('zh');
    });
  }

  @override
  Widget build(BuildContext context) {
    final extension = LtfThemeExtension.materialBaseline();

    return MaterialApp(
      locale: _locale,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      onGenerateTitle: (context) => AppLocalizations.of(context)!.appTitle,
      theme: ThemeData(
        useMaterial3: true,
        colorSchemeSeed: const Color(0xFF3E63DD),
        extensions: <ThemeExtension<dynamic>>[extension],
      ),
      home: _ShellScaffold(
        locale: _locale,
        metrics: widget.metrics,
        onToggleLocale: _toggleLocale,
      ),
    );
  }
}

class _ShellScaffold extends StatelessWidget {
  const _ShellScaffold({
    required this.locale,
    required this.metrics,
    required this.onToggleLocale,
  });

  final Locale locale;
  final LayoutMetrics metrics;
  final VoidCallback onToggleLocale;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final ltfTheme = Theme.of(context).extension<LtfThemeExtension>()!;
    final colorScheme = Theme.of(context).colorScheme;
    final localeStatus =
        locale.languageCode == 'zh' ? l10n.localeZhLabel : l10n.localeEnLabel;

    return Scaffold(
      appBar: AppBar(
        toolbarHeight: metrics.toolbarHeight,
        title: Text(l10n.appTitle),
        actions: <Widget>[
          IconButton(
            key: const Key('toggle-locale-button'),
            tooltip: l10n.switchLanguageTooltip,
            onPressed: onToggleLocale,
            icon: const Icon(Icons.translate),
          ),
        ],
      ),
      body: Center(
        child: Padding(
          padding: EdgeInsets.all(metrics.pagePadding),
          child: DecoratedBox(
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(ltfTheme.surfaceBorderRadius),
              border: Border.all(
                color: colorScheme.outlineVariant,
                width: metrics.cardBorderWidth,
              ),
            ),
            child: Padding(
              padding: EdgeInsets.all(metrics.pagePadding),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: <Widget>[
                  Text(
                    l10n.shellHeadline,
                    style: Theme.of(context).textTheme.headlineSmall,
                  ),
                  SizedBox(height: metrics.sectionSpacing),
                  Text(
                    l10n.shellSubtitle,
                    style: Theme.of(context).textTheme.bodyMedium,
                  ),
                  SizedBox(height: metrics.sectionSpacing),
                  Text(
                    localeStatus,
                    style: Theme.of(context).textTheme.labelLarge,
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
