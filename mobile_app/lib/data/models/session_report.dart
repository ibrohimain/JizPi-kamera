class ReportPerson {
  const ReportPerson({
    required this.name,
    required this.moodUz,
    required this.innerState,
    required this.summary,
  });

  final String name;
  final String moodUz;
  final String innerState;
  final String summary;

  factory ReportPerson.fromJson(Map<String, dynamic> json) {
    return ReportPerson(
      name: (json['display_name'] ?? json['person_id'] ?? 'Nomaʼlum').toString(),
      moodUz: (json['dominant_mood_uz'] ?? json['dominant_mood'] ?? '—').toString(),
      innerState: (json['inner_state'] ?? '').toString(),
      summary: (json['summary'] ?? '').toString(),
    );
  }
}

class SessionReport {
  const SessionReport({
    required this.summary,
    required this.advice,
    required this.people,
    required this.markdownPath,
  });

  final String summary;
  final String advice;
  final List<ReportPerson> people;
  final String markdownPath;

  factory SessionReport.fromJson(Map<String, dynamic> json) {
    final peopleRaw = (json['people'] as List?) ?? const [];
    final paths = (json['paths'] as Map?) ?? const {};
    return SessionReport(
      summary: (json['summary'] ?? '').toString(),
      advice: (json['advice'] ?? '').toString(),
      people: peopleRaw
          .whereType<Map>()
          .map((e) => ReportPerson.fromJson(Map<String, dynamic>.from(e)))
          .toList(),
      markdownPath: (paths['markdown'] ?? '').toString(),
    );
  }
}
