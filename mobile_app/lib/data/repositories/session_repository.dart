import '../models/live_state.dart';
import '../models/session_report.dart';
import '../services/eduvision_api.dart';

class SessionRepository {
  SessionRepository({required this._api});

  final EduVisionApi _api;

  String get baseUrl => _api.baseUrl;

  set baseUrl(String value) => _api.baseUrl = value;

  Future<bool> ping() async {
    final data = await _api.health();
    return data['ok'] == true;
  }

  Future<LiveState> fetchLive() async {
    final data = await _api.live();
    return LiveState.fromJson(data);
  }

  Future<({String sessionId, List<String> identities})> start() async {
    final data = await _api.startSession();
    final identities = ((data['identities'] as List?) ?? const [])
        .map((e) => e.toString())
        .toList();
    return (
      sessionId: (data['session_id'] ?? '').toString(),
      identities: identities,
    );
  }

  Future<SessionReport> stop() async {
    final data = await _api.stopSession();
    return SessionReport.fromJson(data);
  }

  String snapshotUrl({int? bust}) => _api.snapshotUrl(bust: bust);
}
