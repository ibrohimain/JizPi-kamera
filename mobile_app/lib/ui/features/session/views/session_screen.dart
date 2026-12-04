import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../../core/theme.dart';
import '../view_models/session_view_model.dart';
import '../widgets/people_list.dart';
import '../widgets/preview_pane.dart';
import '../widgets/status_chip.dart';

class SessionScreen extends StatefulWidget {
  const SessionScreen({super.key});

  @override
  State<SessionScreen> createState() => _SessionScreenState();
}

class _SessionScreenState extends State<SessionScreen> {
  late final TextEditingController _urlController;

  @override
  void initState() {
    super.initState();
    final vm = context.read<SessionViewModel>();
    _urlController = TextEditingController(text: vm.baseUrl);
    WidgetsBinding.instance.addPostFrameCallback((_) => vm.init());
  }

  @override
  void dispose() {
    _urlController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Container(
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [EduVisionTheme.bg0, EduVisionTheme.bg1, Color(0xFF0D1824)],
          ),
        ),
        child: SafeArea(
          child: Consumer<SessionViewModel>(
            builder: (context, vm, _) {
              final active = vm.live.isActive;
              return Column(
                children: [
                  Padding(
                    padding: const EdgeInsets.fromLTRB(20, 12, 20, 8),
                    child: Row(
                      children: [
                        Container(
                          width: 12,
                          height: 34,
                          decoration: BoxDecoration(
                            borderRadius: BorderRadius.circular(99),
                            gradient: const LinearGradient(
                              begin: Alignment.topCenter,
                              end: Alignment.bottomCenter,
                              colors: [EduVisionTheme.goldSoft, EduVisionTheme.gold],
                            ),
                          ),
                        ),
                        const SizedBox(width: 12),
                        const Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'EduVision',
                                style: TextStyle(
                                  fontSize: 24,
                                  fontWeight: FontWeight.w800,
                                  letterSpacing: -0.5,
                                ),
                              ),
                              Text(
                                'Hybrid sessiya',
                                style: TextStyle(
                                  color: EduVisionTheme.muted,
                                  fontSize: 13,
                                ),
                              ),
                            ],
                          ),
                        ),
                        StatusChip(
                          label: vm.connected ? 'online' : 'offline',
                          tone: vm.connected
                              ? StatusTone.ok
                              : StatusTone.danger,
                        ),
                      ],
                    ),
                  ),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 20),
                    child: Row(
                      children: [
                        Expanded(
                          child: FilledButton(
                            onPressed: vm.busy || active ? null : vm.start,
                            child: const Text('Start'),
                          ),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: OutlinedButton(
                            onPressed: vm.busy || !active ? null : vm.stop,
                            child: const Text('Stop'),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 12),
                  Expanded(
                    child: ListView(
                      padding: const EdgeInsets.fromLTRB(20, 0, 20, 20),
                      children: [
                        PreviewPane(
                          imageUrl: vm.snapshotUrl,
                          status: vm.live.status,
                        ),
                        const SizedBox(height: 14),
                        _Panel(
                          title: 'Holat',
                          child: Text(
                            'Holat: ${vm.live.status}\n'
                            'Markazda: ${vm.live.centerCount}\n'
                            'Sessiya: ${vm.live.sessionId.isEmpty ? "—" : vm.live.sessionId}',
                            style: const TextStyle(height: 1.45),
                          ),
                        ),
                        const SizedBox(height: 12),
                        _Panel(
                          title: 'Shaxslar',
                          child: PeopleList(people: vm.live.people),
                        ),
                        const SizedBox(height: 12),
                        _Panel(
                          title: 'Audio',
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                '${vm.live.audioStatus}\n${vm.live.micName}'.trim(),
                                style: const TextStyle(height: 1.4),
                              ),
                              const SizedBox(height: 8),
                              ClipRRect(
                                borderRadius: BorderRadius.circular(99),
                                child: LinearProgressIndicator(
                                  value: (vm.live.audioRms * 40).clamp(0.0, 1.0),
                                  minHeight: 8,
                                  backgroundColor: Colors.white10,
                                  color: EduVisionTheme.gold,
                                ),
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(height: 12),
                        _Panel(
                          title: 'Nutq / hisobot',
                          child: ConstrainedBox(
                            constraints: const BoxConstraints(minHeight: 140),
                            child: SelectableText(
                              vm.logText.isEmpty ? 'Hali yozuv yoʻq' : vm.logText,
                              style: TextStyle(
                                color: vm.logText.isEmpty
                                    ? EduVisionTheme.muted
                                    : EduVisionTheme.text,
                                height: 1.45,
                              ),
                            ),
                          ),
                        ),
                        const SizedBox(height: 12),
                        _Panel(
                          title: 'Server',
                          child: Row(
                            children: [
                              Expanded(
                                child: TextField(
                                  controller: _urlController,
                                  decoration: const InputDecoration(
                                    hintText: 'http://host:8099',
                                    isDense: true,
                                  ),
                                ),
                              ),
                              const SizedBox(width: 8),
                              IconButton.filled(
                                onPressed: () =>
                                    vm.updateBaseUrl(_urlController.text),
                                icon: const Icon(Icons.save_rounded),
                                style: IconButton.styleFrom(
                                  backgroundColor: EduVisionTheme.gold,
                                  foregroundColor: const Color(0xFF1A140C),
                                ),
                              ),
                            ],
                          ),
                        ),
                        if (vm.error != null) ...[
                          const SizedBox(height: 12),
                          Text(
                            vm.error!,
                            style: const TextStyle(color: EduVisionTheme.danger),
                          ),
                        ],
                      ],
                    ),
                  ),
                ],
              );
            },
          ),
        ),
      ),
    );
  }
}

class _Panel extends StatelessWidget {
  const _Panel({required this.title, required this.child});

  final String title;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: EduVisionTheme.panel.withValues(alpha: 0.92),
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: Colors.white.withValues(alpha: 0.06)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title.toUpperCase(),
            style: const TextStyle(
              color: EduVisionTheme.gold,
              fontSize: 12,
              fontWeight: FontWeight.w700,
              letterSpacing: 1.1,
            ),
          ),
          const SizedBox(height: 8),
          child,
        ],
      ),
    );
  }
}
