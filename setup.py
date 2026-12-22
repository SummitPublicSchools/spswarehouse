import setuptools

with open("README.md", "r") as fh:
    long_description = fh.read()

setuptools.setup(
    name="spswarehouse",
    version="1.1.4",
    author="Summit Public Schools; Harry Li Consulting, LLC",
    author_email="warehouse@summitps.org",
    description="Summit Public Schools Snowflake warehouse",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/SummitPublicSchools/spswarehouse",
    packages=setuptools.find_packages(),
    # This needs to be set so you get the files included by MANIFEST.in
    # when you run "pip install"
    include_package_data=True,
    classifiers=[
        "Programming Language :: Python :: 3",
    ],
    install_requires=[
        'pandas>=2.3.3,<3.0.0',
        # These three packages have a particular tendency to break things when
        # updated, so they stay within one release series. They are ranges rather
        # than exact pins so Airflow 3 can install them: Airflow 3.4.1 requires
        # sqlalchemy>=2.0.50, and snowflake-connector-python before 4.7.3 caps
        # pyOpenSSL below 26, which holds cryptography below what Airflow's SFTP
        # provider needs. The Airflow 2.11.2 server already runs 4.7.3 and 1.11.0.
        'snowflake-sqlalchemy>=1.8.2,<1.12',
        'snowflake-connector-python>=4.7.3,<5.0.0',
        'sqlalchemy>=2.0.50,<2.1',
        'google-api-python-client>=2.188.0,<3.0.0',
        'google-auth-oauthlib>=1.2.4,<2.0.0',
        'gspread>=6.2.1,<7.0.0',
        'gspread-dataframe>=4.0.0,<5.0.0',
        'gspread-formatting>=1.2.1,<2.0.0',
        # PyDrive2 1.21 requires cryptography<44, and Airflow 3 requires 44.0.3+.
        # _oauth2client_patch.py handles the pyOpenSSL change 1.21 was avoiding.
        'PyDrive2>=1.16.2,<1.21',
        'duct-tape>=0.26.6,<1.0.0',
        'requests>=2.32.5,<3.0.0',
        'selenium>=4.40.0,<5.0.0',
    ],
)
