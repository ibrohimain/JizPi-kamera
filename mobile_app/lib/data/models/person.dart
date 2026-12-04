class PersonLive {
  const PersonLive({
    required this.personId,
    required this.displayName,
    required this.mood,
    required this.moodUz,
    required this.moodConfidence,
    required this.innerState,
    required this.bodyCues,
  });

  final String personId;
  final String displayName;
  final String mood;
  final String moodUz;
  final double moodConfidence;
  final String innerState;
  final List<String> bodyCues;

  factory PersonLive.fromJson(Map<String, dynamic> json) {
    return PersonLive(
      personId: (json['person_id'] ?? '').toString(),
      displayName: (json['display_name'] ?? json['person_id'] ?? 'Nomaʼlum').toString(),
      mood: (json['mood'] ?? 'neutral').toString(),
      moodUz: (json['mood_uz'] ?? json['mood'] ?? 'Neytral').toString(),
      moodConfidence: (json['mood_confidence'] as num?)?.toDouble() ?? 0,
      innerState: (json['inner_state'] ?? '').toString(),
      bodyCues: ((json['body_cues'] as List?) ?? const [])
          .map((e) => e.toString())
          .toList(),
    );
  }
}
