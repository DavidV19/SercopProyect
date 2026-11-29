import { Component } from '@angular/core';

import {
  LucideAngularModule,
  ChevronRight,
  UserRound
} from 'lucide-angular';

@Component({
  selector: 'app-header',
  imports: [LucideAngularModule],
  templateUrl: './header.html',
  styleUrl: './header.scss'
})
export class Header {

  protected readonly ChevronRight = ChevronRight;
  protected readonly UserRound = UserRound;

}