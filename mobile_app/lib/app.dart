import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import 'config.dart';
import 'data/repositories/session_repository.dart';
import 'data/services/eduvision_api.dart';
import 'ui/core/theme.dart';
import 'ui/features/session/view_models/session_view_model.dart';
import 'ui/features/session/views/session_screen.dart';

class EduVisionApp extends StatelessWidget {
  const EduVisionApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        Provider(
          create: (_) => EduVisionApi(baseUrl: AppConfig.defaultBaseUrl),
          dispose: (_, api) => api.dispose(),
        ),
        ProxyProvider<EduVisionApi, SessionRepository>(
          update: (context, api, previous) => SessionRepository(api: api),
        ),
        ChangeNotifierProxyProvider<SessionRepository, SessionViewModel>(
          create: (context) => SessionViewModel(
            repository: context.read<SessionRepository>(),
          ),
          update: (context, repo, previous) =>
              previous ?? SessionViewModel(repository: repo),
        ),
      ],
      child: MaterialApp(
        title: 'EduVision',
        debugShowCheckedModeBanner: false,
        theme: EduVisionTheme.dark(),
        home: const SessionScreen(),
      ),
    );
  }
}
