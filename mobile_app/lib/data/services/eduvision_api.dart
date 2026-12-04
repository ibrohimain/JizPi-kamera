import 'dart:convert';

import 'package:http/http.dart' as http;

class EduVisionApi {
  EduVisionApi({required this.baseUrl, http.Client? client})
      : _client = client ?? http.Client();

  String baseUrl;
  final http.Client _client;

  Uri _uri(String path) {
    final normalized = baseUrl.endsWith('/')
        ? baseUrl.substring(0, baseUrl.length - 1)
        : baseUrl;
    return Uri.parse('$normalized$path');
  }

  Future<Map<String, dynamic>> health() async {
    final res = await _client.get(_uri('/api/health')).timeout(const Duration(seconds: 8));
    return _decode(res);
  }

  Future<Map<String, dynamic>> live() async {
    final res = await _client.get(_uri('/api/live')).timeout(const Duration(seconds: 8));
    return _decode(res);
  }

  Future<Map<String, dynamic>> startSession() async {
    final res = await _client
        .post(_uri('/api/session/start'))
        .timeout(const Duration(seconds: 20));
    return _decode(res);
  }

  Future<Map<String, dynamic>> stopSession() async {
    final res = await _client
        .post(_uri('/api/session/stop'))
        .timeout(const Duration(seconds: 30));
    return _decode(res);
  }

  String snapshotUrl({int? bust}) {
    final q = bust == null ? '' : '?t=$bust';
    final normalized = baseUrl.endsWith('/')
        ? baseUrl.substring(0, baseUrl.length - 1)
        : baseUrl;
    return '$normalized/api/snapshot.jpg$q';
  }

  Map<String, dynamic> _decode(http.Response res) {
    Map<String, dynamic> body = {};
    if (res.body.isNotEmpty) {
      final decoded = jsonDecode(res.body);
      if (decoded is Map<String, dynamic>) {
        body = decoded;
      } else if (decoded is Map) {
        body = Map<String, dynamic>.from(decoded);
      }
    }
    if (res.statusCode >= 400) {
      final detail = body['detail'];
      throw EduVisionApiException(
        statusCode: res.statusCode,
        message: detail?.toString() ?? 'HTTP ${res.statusCode}',
      );
    }
    return body;
  }

  void dispose() => _client.close();
}

class EduVisionApiException implements Exception {
  EduVisionApiException({required this.statusCode, required this.message});

  final int statusCode;
  final String message;

  @override
  String toString() => message;
}
