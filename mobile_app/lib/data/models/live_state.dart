import 'person.dart';

class Utterance {
  const Utterance({required this.text, required this.topic});

  final String text;
  final String topic;

  factory Utterance.fromJson(Map<String, dynamic> json) {
    return Utterance(
      text: (json['text'] ?? '').toString(),
      topic: (json['topic'] ?? '').toString(),
    );
  }
}

class LiveState {
  const LiveState({
    required this.status,
    required this.centerCount,
    required this.sessionId,
    required this.people,
    required this.audioStatus,
    required this.audioRms,
    required this.micName,
    required this.utterances,
    this.moodUz,
  });

  final String status;
  final int centerCount;
  final String sessionId;
  final List<PersonLive> people;
  final String audioStatus;
  final double audioRms;
  final String micName;
  final List<Utterance> utterances;
  final String? moodUz;

  bool get isActive => status == 'running' || status == 'camera_error';

  factory LiveState.idle() => const LiveState(
        status: 'idle',
        centerCount: 0,
        sessionId: '',
        people: [],
        audioStatus: '—',
        audioRms: 0,
        micName: '',
        utterances: [],
      );

  factory LiveState.fromJson(Map<String, dynamic> json) {
    final peopleRaw = (json['people'] as List?) ?? const [];
    final uttRaw = (json['utterances'] as List?) ?? const [];
    return LiveState(
      status: (json['status'] ?? 'idle').toString(),
      centerCount: (json['center_count'] as num?)?.toInt() ?? 0,
      sessionId: (json['session_id'] ?? '').toString(),
      people: peopleRaw
          .whereType<Map>()
          .map((e) => PersonLive.fromJson(Map<String, dynamic>.from(e)))
          .toList(),
      audioStatus: (json['audio_status'] ?? '—').toString(),
      audioRms: (json['audio_rms'] as num?)?.toDouble() ?? 0,
      micName: (json['mic_name'] ?? '').toString(),
      utterances: uttRaw
          .whereType<Map>()
          .map((e) => Utterance.fromJson(Map<String, dynamic>.from(e)))
          .toList(),
      moodUz: json['mood_uz']?.toString(),
    );
  }
}
