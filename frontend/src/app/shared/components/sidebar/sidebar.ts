import { Component } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';

import {
  LucideAngularModule,
  ScanText,
  LayoutDashboard,
  FolderOpen,
  CirclePlus,
  Files,
  ClipboardCheck,
  ChartColumn,
  History,
  Settings
} from 'lucide-angular';

@Component({
  selector: 'app-sidebar',
  imports: [
    RouterLink,
    RouterLinkActive,
    LucideAngularModule
  ],
  templateUrl: './sidebar.html',
  styleUrl: './sidebar.scss'
})
export class Sidebar {

  protected readonly ScanText = ScanText;
  protected readonly Settings = Settings;

  protected readonly generalItems = [
    {
  label: 'Dashboard',
  icon: LayoutDashboard,
  route: '/dashboard',
  enabled: true
    },
    {
      label: 'Expedientes',
      icon: FolderOpen,
      route: '/procurement',
      enabled: false
    },
    {
      label: 'Nueva evaluación',
      icon: CirclePlus,
      route: '/evaluations/new',
      enabled: true
    },
    {
  label: 'Historial',
  icon: History,
  route: '/history',
  enabled: true
},
  ];

  protected readonly analysisItems = [
    {
      label: 'Extracción de requisitos',
      icon: ScanText,
      route: '/requirements',
      enabled: false
    },
    {
      label: 'Evidencias técnicas',
      icon: Files,
      route: '/evidence',
      enabled: false
    },
    {
      label: 'Cumplimiento',
      icon: ClipboardCheck,
      route: '/compliance',
      enabled: false
    },
    {
      label: 'Reportes',
      icon: ChartColumn,
      route: '/reports',
      enabled: false
    },
    {
      label: 'Historial',
      icon: History,
      route: '/history',
      enabled: false
    }
  ];
}