import 'package:flutter/widgets.dart';

/// 冻结的不可变布局度量契约（ADR-6 骨架）。
/// 任何主题切换均禁止改变组件外接盒尺寸与坐标。
@immutable
class LayoutMetrics {
  const LayoutMetrics({
    this.toolbarHeight = 48.0,
    this.pagePadding = 24.0,
    this.sectionSpacing = 12.0,
    this.cardBorderWidth = 1.0,
  });

  final double toolbarHeight;
  final double pagePadding;
  final double sectionSpacing;
  final double cardBorderWidth;
}
