// FAKE TEST DATA. Every name, package and message here is invented and only the *.test.mjs files use it.
// Never use it in a conversion: real names come from the source project (inventory.json and ledger.json of the slice).
//
// Business domains for the JavaScript tests. The checks must work for every target project, so the tests run them over
// several unrelated ones. The domains differ in the shape of their names, not only in the words. Values are written out:
// deriving one from another would repeat what the checks do.
import { test } from 'node:test'

export const DOMAINS = [
  {
    name: 'clinic',
    basePackage: 'com.example.clinic',
    app: 'ClinicApplication',
    type: 'Patient',
    plural: 'patients',
    variable: 'patients',
    set: 'Patients',
    table: 'patients',
    message: 'Patient is already registered',
    other: { type: 'Appointment', plural: 'appointments', variable: 'appointments' },
  },
  {
    // Irregular plural, deeper package.
    name: 'harbour',
    basePackage: 'org.acme.port.ops',
    app: 'HarbourApplication',
    type: 'Facility',
    plural: 'facilities',
    variable: 'facilities',
    set: 'Facilities',
    table: 'facilities',
    message: 'Facility has no free berth',
    other: { type: 'Vessel', plural: 'vessels', variable: 'vessels' },
  },
  {
    // Several words: another spelling in the route, the code and the table.
    name: 'laboratory',
    basePackage: 'com.example.laboratory',
    app: 'LaboratoryApplication',
    type: 'LabResult',
    plural: 'lab-results',
    variable: 'labResults',
    set: 'LabResults',
    table: 'lab_results',
    message: 'Lab result was already released',
    other: { type: 'BloodSample', plural: 'blood-samples', variable: 'bloodSamples' },
  },
  {
    // A business type with the same suffix as the Spring Boot bootstrap class.
    name: 'lending',
    basePackage: 'nl.example.lending',
    app: 'LendingApplication',
    type: 'LoanApplication',
    plural: 'loan-applications',
    variable: 'loanApplications',
    set: 'LoanApplications',
    table: 'loan_applications',
    message: 'Loan application was withdrawn',
    other: { type: 'Borrower', plural: 'borrowers', variable: 'borrowers' },
  },
]

/** Folder of the base package, below the target root. */
export const javaFolder = (domain) => `src/main/java/${domain.basePackage.split('.').join('/')}`

/** One test per domain, so that a failure names the domain. */
export function forEachDomain(title, run) {
  for (const domain of DOMAINS) test(`${title} [${domain.name}]`, () => run(domain))
}
