import 'package:flutter/widgets.dart';

/// 主题装饰画笔抽象接口（ADR-6 骨架）。
/// 所有边框与表面装饰必须绘制在给定矩形内，不得修改外部盒模型占位尺寸。
abstract class ChromePainter {
  const ChromePainter();

  void paintPanelFrame(Canvas canvas, Size size);
}
