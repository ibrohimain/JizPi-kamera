import 'dart:async';

import 'package:flutter/foundation.dart';

import '../../../../config.dart';
import '../../../../data/models/live_state.dart';
import '../../../../data/models/session_report.dart';
import '../../../../data/repositories/session_repository.dart';

class SessionViewModel extends ChangeNotifier {
  SessionViewModel({required this._repository});

  final SessionRepository _repository;

  LiveState live = LiveState.idle();
  SessionReport? lastReport;
  String logText = '';
  String? error;
  bool busy = false;
  bool connected = false;
  int snapshotBust = 0;
  String baseUrl = AppConfig.defaultBaseUrl;

  Timer? _liveTimer;
  Timer? _snapTimer;
  final Set<String> _seenUtterances = {};

  Future<void> init() async {
    _repository.baseUrl = baseUrl;
    await refreshConnection();
    _liveTimer?.cancel();
    _liveTimer = Timer.periodic(AppConfig.livePollInterval, (_) => _pollLive());
    _snapTimer?.cancel();
    _snapTimer = Timer.periodic(AppConfig.snapshotInterval, (_) {
      snapshotBust = DateTime.now().millisecondsSinceEpoch;
      notifyListeners();
    });
  }

  Future<void> refreshConnection() async {
    try {
      connected = await _repository.ping();
      error = null;
    } catch (e) {
      connected = false;
      error = e.toString();
    }
    notifyListeners();
  }

  Future<void> updateBaseUrl(String value) async {
    baseUrl = value.trim();
    _repository.baseUrl = baseUrl;
    await refreshConnection();
  }

  String get snapshotUrl => _repository.snapshotUrl(bust: snapshotBust);

  Future<void> start() async {
    if (busy) return;
    busy = true;
    error = null;
    notifyListeners();
    try {
      final started = await _repository.start();
      _seenUtterances.clear();
      lastReport = null;
      logText =
          'Sessiya: ${started.sessionId}\nIdentifikatsiya: ${started.identities.isEmpty ? "yoʻq" : started.identities.join(", ")}\n\n';
      await _pollLive();
    } catch (e) {
      error = e.toString();
    } finally {
      busy = false;
      notifyListeners();
    }
  }

  Future<void> stop() async {
    if (busy) return;
    busy = true;
    error = null;
    notifyListeners();
    try {
      final report = await _repository.stop();
      lastReport = report;
      final buffer = StringBuffer(logText);
      buffer.writeln('\n=== HISOBOT ===');
      buffer.writeln(report.summary);
      for (final p in report.people) {
        buffer.writeln('\n— ${p.name}: ${p.moodUz} | ${p.innerState}');
        if (p.summary.isNotEmpty) buffer.writeln('  ${p.summary}');
      }
      if (report.advice.isNotEmpty) {
        buffer.writeln('\n${report.advice}');
      }
      logText = buffer.toString();
      await _pollLive();
    } catch (e) {
      error = e.toString();
    } finally {
      busy = false;
      notifyListeners();
    }
  }

  Future<void> _pollLive() async {
    try {
      final next = await _repository.fetchLive();
      live = next;
      connected = true;
      for (final u in next.utterances) {
        final key = '${u.text}|${u.topic}';
        if (_seenUtterances.add(key)) {
          logText += '🗣 ${u.text}\n   mavzu: ${u.topic.isEmpty ? "—" : u.topic}\n\n';
        }
      }
      error = null;
      notifyListeners();
    } catch (e) {
      connected = false;
      // Keep polling; surface soft error.
      error = e.toString();
      notifyListeners();
    }
  }

  @override
  void dispose() {
    _liveTimer?.cancel();
    _snapTimer?.cancel();
    super.dispose();
  }
}
