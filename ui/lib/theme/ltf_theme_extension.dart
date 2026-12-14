import 'dart:ui';

import 'package:material_ui/material_ui.dart';

/// 皮肤视觉令牌扩展（ADR-6 骨架：独立 UI / 代码 / 表格三类字体与皮肤参数）。
@immutable
class LtfThemeExtension extends ThemeExtension<LtfThemeExtension> {
  const LtfThemeExtension({
    required this.uiFontFamily,
    required this.codeFontFamily,
    required this.tableFontFamily,
    required this.surfaceBorderRadius,
  });

  factory LtfThemeExtension.materialBaseline() {
    return const LtfThemeExtension(
      uiFontFamily: 'sans-serif',
      codeFontFamily: 'monospace',
      tableFontFamily: 'monospace',
      surfaceBorderRadius: 8.0,
    );
  }

  final String uiFontFamily;
  final String codeFontFamily;
  final String tableFontFamily;
  final double surfaceBorderRadius;

  @override
  LtfThemeExtension copyWith({
    String? uiFontFamily,
    String? codeFontFamily,
    String? tableFontFamily,
    double? surfaceBorderRadius,
  }) {
    return LtfThemeExtension(
      uiFontFamily: uiFontFamily ?? this.uiFontFamily,
      codeFontFamily: codeFontFamily ?? this.codeFontFamily,
      tableFontFamily: tableFontFamily ?? this.tableFontFamily,
      surfaceBorderRadius: surfaceBorderRadius ?? this.surfaceBorderRadius,
    );
  }

  @override
  LtfThemeExtension lerp(
    covariant ThemeExtension<LtfThemeExtension>? other,
    double t,
  ) {
    if (other is! LtfThemeExtension) {
      return this;
    }
    return LtfThemeExtension(
      uiFontFamily: t < 0.5 ? uiFontFamily : other.uiFontFamily,
      codeFontFamily: t < 0.5 ? codeFontFamily : other.codeFontFamily,
      tableFontFamily: t < 0.5 ? tableFontFamily : other.tableFontFamily,
      surfaceBorderRadius:
          lerpDouble(surfaceBorderRadius, other.surfaceBorderRadius, t) ??
              surfaceBorderRadius,
    );
  }
}
