import { TestBed } from '@angular/core/testing';

import { EvaluationHistory } from './evaluation-history';

describe('EvaluationHistory', () => {
  let service: EvaluationHistory;

  beforeEach(() => {
    TestBed.configureTestingModule({});
    service = TestBed.inject(EvaluationHistory);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
});
