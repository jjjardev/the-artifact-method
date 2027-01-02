import 'package:flutter_test/flutter_test.dart';
import 'package:tam_flutter_starter/main.dart';

void main() {
  testWidgets('shows starter text', (tester) async {
    await tester.pumpWidget(const TamStarterApp());
    expect(find.text('Starter ready'), findsOneWidget);
  });
}
