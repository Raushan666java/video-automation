import 'package:flutter/material.dart';
void main() => runApp(const CreatorFlowApp());
class CreatorFlowApp extends StatelessWidget {
  const CreatorFlowApp({super.key});
  @override Widget build(BuildContext context) => MaterialApp(title:'CreatorFlow AI',theme:ThemeData(brightness:Brightness.dark,colorSchemeSeed:Colors.deepPurple,useMaterial3:true),home:const DashboardPage());
}
class DashboardPage extends StatelessWidget {
  const DashboardPage({super.key});
  @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('CreatorFlow AI')),body:ListView(padding:const EdgeInsets.all(20),children:[
    const Text('Creator Studio',style:TextStyle(fontSize:28,fontWeight:FontWeight.bold)),
    const SizedBox(height:12),const Text('Mobile UI starter — API integration is an upcoming milestone.'),
    Card(child:ListTile(leading:const Icon(Icons.auto_awesome),title:const Text('AI Script Studio'),subtitle:const Text('Research and drafts'))),
    const Card(child:ListTile(leading:Icon(Icons.movie_creation_outlined),title:Text('My Projects'),subtitle:Text('Backend connection planned'))),
    const Card(child:ListTile(leading:Icon(Icons.calendar_month),title:Text('Publishing calendar'),subtitle:Text('Publishing requires platform API approval')))
  ]));
}
