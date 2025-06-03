import re
from typing import Optional

from pydantic import Field, field_validator

from app.server.models.generic import BaseModel
from app.server.utils.schema_util import ObjectId


class BillingAddressUpdateDB(BaseModel):
    country: Optional[ObjectId] = Field(None, description='Country of the billing address', examples=['6479c2071183add75cda4db1'])
    state: Optional[ObjectId] = Field(None, description='State of the billing address', examples=['6479c620a93f95115d359239'])
    city: Optional[ObjectId] = Field(None, description='City of the billing address', examples=['6479ed63fe992bcffe295223'])
    street_address: Optional[str] = Field(None, description='Street address of the billing address', examples=['123 Main St'], min_length=1, max_length=100)
    zip_code: Optional[str] = Field(None, description='Postal code of the billing address', pattern='^[1-9][0-9]{5}$', examples=['110001'], min_length=6, max_length=6)


class OrganisationCreateRequest(BaseModel):
    company_name: str = Field(..., description='Name of the organisation', examples=['Example Org'], min_length=1, max_length=25)
    company_tagline: Optional[str] = Field(None, description='Tagline of the organisation', examples=['Example Tagline'], min_length=1, max_length=100)
    billing_address: Optional[BillingAddressUpdateDB] = Field(None, description='Billing address of the organisation')
    comapany_gst_number: Optional[str] = Field(None, description='GST number of the organisation', examples=['27AAPFU0939F1ZV'], min_length=1, max_length=15)
    company_logo: Optional[str] = Field('', description='Blob URL of the Company logo of the organisation')

    @field_validator('comapany_gst_number')
    @classmethod
    def validate_gst_number(cls, v):
        if v is None:
            return v
        if not re.match(r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$', v):
            raise ValueError('Invalid GST Number format.')

        return v


class OrganisationCreateDB(BaseModel):
    company_name: str = Field(..., description='Name of the organisation', examples=['Example Org'], min_length=1, max_length=25)
    company_tagline: Optional[str] = Field(None, description='Tagline of the organisation', examples=['Example Tagline'], min_length=1, max_length=100)
    billing_address: Optional[BillingAddressUpdateDB] = Field(None, description='Billing address of the organisation')
    comapany_gst_number: Optional[str] = Field(None, description='GST number of the organisation', examples=['27AAPFU0939F1ZV'], min_length=1, max_length=15)
    company_logo: Optional[str] = Field(None, description='Blob URL of the Company logo of the organisation')


class OrganisationUpdateDB(BaseModel):
    company_name: Optional[str] = Field(None, description='Name of the organisation', examples=['Example Org'], min_length=1, max_length=25)
    company_tagline: Optional[str] = Field(None, description='Tagline of the organisation', examples=['Example Tagline'], min_length=1, max_length=100)
    billing_address: Optional[BillingAddressUpdateDB] = Field(None, description='Billing address of the organisation')
    comapany_gst_number: Optional[str] = Field(None, description='GST number of the organisation', examples=['27AAPFU0939F1ZV'], min_length=1, max_length=15)
    company_logo: Optional[str] = Field(None, description='Blob URL of the Company logo of the organisation')


class OrganisationDetailsRequest(BaseModel):
    company_name: Optional[str] = Field(None, description='Name of the organisation', examples=['Example Org'], min_length=1, max_length=25)
    company_tagline: Optional[str] = Field(None, description='Tagline of the organisation', examples=['Example Tagline'], min_length=1, max_length=100)
    billing_address: Optional[BillingAddressUpdateDB] = Field(None, description='Billing address of the organisation')
    comapany_gst_number: Optional[str] = Field(None, description='GST number of the organisation', examples=['27AAPFU0939F1ZV'], min_length=1, max_length=15)
    company_logo: Optional[str] = Field(None, description='Blob URL of the Company logo of the organisation')

    @field_validator('comapany_gst_number')
    @classmethod
    def validate_gst_number(cls, v):
        if v is None:
            return v
        if not re.match(r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$', v):
            raise ValueError('Invalid GST Number format.')

        return v
