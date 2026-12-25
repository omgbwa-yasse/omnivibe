from omni.vertical import VResource

from . import services as s
from .models import Admission, Bed, Encounter, MedicalAct, Patient, Prescription, Ward
from .workflows import admission_flow, bed_flow, encounter_flow

M = "hospital"
patients = VResource(model=Patient, endpoint=f"{M}/patients", module=M, label="Patients", validate=s.validate_patient,
                     numbering={"setting": "numbering.patient_pattern", "name": "patient"},
                     fields=["id", "entity_id", "number", "contact_id", "birth_date", "sex", "blood_group", "allergies",
                             "emergency_contact", "insurer_id", "policy_number", "coverage_percent"],
                     writable=["contact_id", "birth_date", "sex", "blood_group", "allergies", "emergency_contact",
                               "insurer_id", "policy_number", "coverage_percent"],
                     filters={"number", "contact_id", "insurer_id"}, ordering="number",
                     actions={"record": s.patient_record})
wards = VResource(model=Ward, endpoint=f"{M}/wards", module=M, label="Services d'hospitalisation",
                  fields=["id", "entity_id", "code", "name", "kind", "day_rate", "order", "is_active"],
                  writable=["code", "name", "kind", "day_rate", "order", "is_active"], filters={"code", "kind"},
                  ordering="order")
beds = VResource(model=Bed, endpoint=f"{M}/beds", module=M, label="Lits", group="Configuration", workflow=bed_flow,
                 fields=["id", "entity_id", "ward_id", "code", "status", "status_reason"],
                 writable=["ward_id", "code"], filters={"ward_id"}, ordering="code")
encounters = VResource(model=Encounter, endpoint=f"{M}/encounters", module=M, label="Consultations",
                       workflow=encounter_flow,
                       numbering={"setting": "numbering.encounter_pattern", "name": "encounter", "date_field": "date"},
                       fields=["id", "entity_id", "number", "patient_id", "date", "kind", "practitioner_id", "reason",
                               "temperature", "blood_pressure", "pulse", "weight", "examination", "diagnosis",
                               "icd10", "total", "insurer_share", "invoice_id", "status", "status_reason"],
                       writable=["patient_id", "date", "kind", "practitioner_id", "reason", "temperature",
                                 "blood_pressure", "pulse", "weight", "examination", "diagnosis", "icd10"],
                       filters={"patient_id", "date", "kind", "practitioner_id", "number"}, ordering="-date")
admissions = VResource(model=Admission, endpoint=f"{M}/admissions", module=M, label="Hospitalisations",
                       workflow=admission_flow, validate=s.validate_admission,
                       numbering={"setting": "numbering.admission_pattern", "name": "admission",
                                  "date_field": "admitted_on"},
                       fields=["id", "entity_id", "number", "patient_id", "bed_id", "admitted_on", "reason",
                               "practitioner_id", "discharged_on", "discharge_summary", "total", "insurer_share",
                               "invoice_id", "status", "status_reason"],
                       writable=["patient_id", "bed_id", "admitted_on", "reason", "practitioner_id",
                                 "discharge_summary"],
                       filters={"patient_id", "bed_id", "number"}, ordering="-admitted_on")
prescriptions = VResource(model=Prescription, endpoint=f"{M}/prescriptions", module=M, label="Prescriptions",
                          validate=s.validate_prescription,
                          fields=["id", "entity_id", "encounter_id", "drug", "dosage", "duration_days",
                                  "instructions", "allergy_override"],
                          writable=["encounter_id", "drug", "dosage", "duration_days", "instructions",
                                    "allergy_override"], filters={"encounter_id"})
acts = VResource(model=MedicalAct, endpoint=f"{M}/acts", module=M, label="Actes et fournitures",
                 validate=s.validate_act,
                 fields=["id", "entity_id", "encounter_id", "admission_id", "kind", "product_id", "description",
                         "date", "quantity", "unit_price", "performed_by_id"],
                 writable=["encounter_id", "admission_id", "kind", "product_id", "description", "date", "quantity",
                           "unit_price", "performed_by_id"],
                 filters={"encounter_id", "admission_id", "kind"}, extra={"amount": lambda x: str(x.amount)})
urlpatterns = (patients.urls() + wards.urls() + beds.urls() + encounters.urls() + admissions.urls()
               + prescriptions.urls() + acts.urls())

from . import dashboard  # noqa: E402,F401  (registers the indicators of /apps/hospital)
