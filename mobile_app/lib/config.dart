class AppConfig {
  const AppConfig._();

  /// Production Contabo server (EduVision web API).
  static const String defaultBaseUrl = 'http://173.249.47.202:8099';

  static const Duration livePollInterval = Duration(milliseconds: 800);
  static const Duration snapshotInterval = Duration(milliseconds: 350);
}
