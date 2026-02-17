%global modname ov02c10

Name:           akmod-%{modname}
Version:        1.0.0
Release:        1%{?dist}
Summary:        Akmod package for the %{modname} kernel module

License:        GPLv2
URL:            https://github.com/jandor/galaxybook3-ov02c10-fix

Source0:        %{modname}-%{version}.tar.gz

BuildRequires:  akmods
BuildRequires:  kernel-devel

%description
This package provides the akmod package for the %{modname} kernel module.

%prep
%setup -q -c -n %{modname}-%{version}

%build
# Nothing to do here, akmods will do the building

%install
# Create the source directory for akmods
mkdir -p %{buildroot}/usr/src/%{modname}-%{version}/
# Copy the source files
cp -r ./* %{buildroot}/usr/src/%{modname}-%{version}/

%kmod_package

%changelog
* Tue Feb 18 2025 Your Name <your.email@example.com> - 1.0.0-1
- Initial release
