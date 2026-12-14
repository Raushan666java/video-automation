import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

void main() => runApp(const CreatorFlowApp());

/// Android emulator uses 10.0.2.2; physical devices must use the LAN IP
/// of your computer. For production use a secured HTTPS API endpoint.
const apiUrl = String.fromEnvironment('CREATORFLOW_API', defaultValue: 'http://10.0.2.2:8000');

class CreatorFlowApp extends StatelessWidget {
  const CreatorFlowApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'CreatorFlow AI',
    theme: ThemeData(brightness: Brightness.dark, colorSchemeSeed: Colors.deepPurple, useMaterial3: true),
    home: const ProjectScreen(),
  );
}

class ProjectScreen extends StatefulWidget {
  const ProjectScreen({super.key});
  @override
  State<ProjectScreen> createState() => _ProjectScreenState();
}

class _ProjectScreenState extends State<ProjectScreen> {
  final topic = TextEditingController();
  String language = 'Hindi';
  List<dynamic> projects = [];
  bool loading = false;
  String error = '';

  @override
  void initState() {
    super.initState();
    loadProjects();
  }

  @override
  void dispose() {
    topic.dispose();
    super.dispose();
  }

  Future<void> loadProjects() async {
    setState(() { loading = true; error = ''; });
    try {
      final response = await http.get(Uri.parse('$apiUrl/api/v1/projects'));
      if (response.statusCode != 200) throw Exception('API returned ${response.statusCode}');
      if (mounted) setState(() => projects = jsonDecode(response.body) as List<dynamic>);
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  Future<void> createProject() async {
    if (topic.text.trim().length < 5) return;
    setState(() { loading = true; error = ''; });
    try {
      final response = await http.post(
        Uri.parse('$apiUrl/api/v1/projects'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'topic': topic.text.trim(), 'language': language, 'format': 'short'}),
      );
      if (response.statusCode != 201) throw Exception(response.body);
      topic.clear();
      await loadProjects();
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('CreatorFlow AI'), actions: [
      IconButton(icon: const Icon(Icons.refresh), onPressed: loading ? null : loadProjects),
    ]),
    body: ListView(padding: const EdgeInsets.all(20), children: [
      const Text('Creator Studio', style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold)),
      const Text('Create projects on the shared CreatorFlow backend.'),
      const SizedBox(height: 24),
      TextField(controller: topic, maxLength: 300, decoration: const InputDecoration(labelText: 'Video topic', border: OutlineInputBorder())),
      DropdownButtonFormField<String>(
        value: language,
        items: ['Hindi', 'English', 'Hinglish'].map((x) => DropdownMenuItem(value: x, child: Text(x))).toList(),
        onChanged: (v) => setState(() => language = v ?? 'Hindi'),
      ),
      const SizedBox(height: 12),
      FilledButton(onPressed: loading ? null : createProject, child: const Text('Create project')),
      if (error.isNotEmpty) Text(error, style: const TextStyle(color: Colors.redAccent)),
      const SizedBox(height: 24),
      const Text('Projects', style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
      for (final p in projects)
        Card(child: ListTile(
          title: Text(p['topic'] as String? ?? ''),
          subtitle: Text('${p['language']} · ${p['status']}'),
          trailing: const Icon(Icons.chevron_right),
        )),
      if (loading) const Center(child: CircularProgressIndicator()),
    ]),
  );
}
