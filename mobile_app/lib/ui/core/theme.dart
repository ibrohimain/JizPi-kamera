import 'package:material_ui/material_ui.dart';

class EduVisionTheme {
  const EduVisionTheme._();

  static const Color bg0 = Color(0xFF0B1420);
  static const Color bg1 = Color(0xFF122033);
  static const Color panel = Color(0xFF152636);
  static const Color gold = Color(0xFFC6A36A);
  static const Color goldSoft = Color(0xFFE2C48A);
  static const Color text = Color(0xFFF2EEE6);
  static const Color muted = Color(0xFF9AABBC);
  static const Color ok = Color(0xFF5FBF8F);
  static const Color danger = Color(0xFFD46A6A);

  static ThemeData dark() {
    final base = ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      colorScheme: const ColorScheme.dark(
        primary: gold,
        onPrimary: Color(0xFF1A140C),
        secondary: goldSoft,
        surface: panel,
        onSurface: text,
        error: danger,
      ),
      scaffoldBackgroundColor: bg0,
    );

    return base.copyWith(
      appBarTheme: const AppBarTheme(
        backgroundColor: Colors.transparent,
        elevation: 0,
        centerTitle: false,
        titleTextStyle: TextStyle(
          color: text,
          fontSize: 22,
          fontWeight: FontWeight.w800,
          letterSpacing: -0.4,
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size(120, 48),
          backgroundColor: gold,
          foregroundColor: const Color(0xFF1A140C),
          textStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(999)),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          minimumSize: const Size(120, 48),
          foregroundColor: text,
          side: BorderSide(color: gold.withValues(alpha: 0.35)),
          textStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(999)),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: bg1,
        hintStyle: const TextStyle(color: muted),
        labelStyle: const TextStyle(color: muted),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: BorderSide(color: gold.withValues(alpha: 0.2)),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: BorderSide(color: gold.withValues(alpha: 0.2)),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: gold),
        ),
      ),
    );
  }
}
