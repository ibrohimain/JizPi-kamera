import 'package:eduvision_app/app.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('EduVision brand ko‘rinadi', (tester) async {
    await tester.pumpWidget(const EduVisionApp());
    await tester.pump();
    expect(find.text('EduVision'), findsOneWidget);
  });
}
