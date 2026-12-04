import 'package:material_ui/material_ui.dart';

import '../../../core/theme.dart';
import 'status_chip.dart';

class PreviewPane extends StatelessWidget {
  const PreviewPane({
    super.key,
    required this.imageUrl,
    required this.status,
  });

  final String imageUrl;
  final String status;

  StatusTone get _tone {
    if (status == 'running') return StatusTone.running;
    if (status == 'camera_error') return StatusTone.danger;
    if (status == 'finished') return StatusTone.idle;
    return StatusTone.idle;
  }

  @override
  Widget build(BuildContext context) {
    return AspectRatio(
      aspectRatio: 16 / 10,
      child: ClipRRect(
        borderRadius: BorderRadius.circular(18),
        child: Stack(
          fit: StackFit.expand,
          children: [
            ColoredBox(
              color: Colors.black,
              child: Image.network(
                imageUrl,
                fit: BoxFit.cover,
                gaplessPlayback: true,
                errorBuilder: (context, error, stackTrace) => const Center(
                  child: Text(
                    'Preview ulanmadi',
                    style: TextStyle(color: EduVisionTheme.muted),
                  ),
                ),
                loadingBuilder: (context, child, progress) {
                  if (progress == null) return child;
                  return const Center(
                    child: CircularProgressIndicator(color: EduVisionTheme.gold),
                  );
                },
              ),
            ),
            Positioned(
              left: 12,
              top: 12,
              child: StatusChip(label: status, tone: _tone),
            ),
          ],
        ),
      ),
    );
  }
}
