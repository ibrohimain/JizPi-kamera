import 'package:material_ui/material_ui.dart';

import '../../../../data/models/person.dart';
import '../../../core/theme.dart';

class PeopleList extends StatelessWidget {
  const PeopleList({super.key, required this.people});

  final List<PersonLive> people;

  @override
  Widget build(BuildContext context) {
    if (people.isEmpty) {
      return const Text(
        'Markazda yoʻq',
        style: TextStyle(color: EduVisionTheme.muted),
      );
    }

    return Column(
      children: people.map((p) {
        final cues = p.bodyCues.take(3).join(', ');
        return Container(
          width: double.infinity,
          margin: const EdgeInsets.only(bottom: 8),
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: const Color(0xFF080E16).withValues(alpha: 0.45),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: Colors.white.withValues(alpha: 0.05)),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                p.displayName,
                style: const TextStyle(fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 2),
              Text(
                '${p.moodUz} (${p.moodConfidence.toStringAsFixed(2)}) · ${p.innerState}'
                '${cues.isEmpty ? '' : '\n$cues'}',
                style: const TextStyle(
                  color: EduVisionTheme.muted,
                  height: 1.35,
                  fontSize: 13,
                ),
              ),
            ],
          ),
        );
      }).toList(),
    );
  }
}
