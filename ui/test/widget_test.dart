import 'package:flutter_test/flutter_test.dart';
import 'package:lattefly_ui/app.dart';
import 'package:material_ui/material_ui.dart';

void main() {
  testWidgets('桌面壳默认渲染中文 .arb 文案并支持切换英文', (WidgetTester tester) async {
    await tester.pumpWidget(const LatteFlyApp());
    await tester.pumpAndSettle();

    expect(find.text('LatteFly 运维工作台'), findsOneWidget);
    expect(find.text('LatteFly 桌面工作台骨架已就绪'), findsOneWidget);
    expect(find.text('当前语言：简体中文'), findsOneWidget);

    await tester.tap(find.byKey(const Key('toggle-locale-button')));
    await tester.pumpAndSettle();

    expect(find.text('LatteFly Ops Workbench'), findsOneWidget);
    expect(find.text('LatteFly Thin Desktop Shell Ready'), findsOneWidget);
    expect(find.text('Current Language: English'), findsOneWidget);

    await tester.tap(find.byKey(const Key('toggle-locale-button')));
    await tester.pumpAndSettle();

    expect(find.text('LatteFly 运维工作台'), findsOneWidget);
    expect(find.text('当前语言：简体中文'), findsOneWidget);
  });
}
